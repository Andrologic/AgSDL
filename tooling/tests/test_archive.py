"""End-to-end tests for portable project archives and offline history."""

import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

TOOLING = Path(__file__).resolve().parents[1]
EXAMPLE = TOOLING.parent / "examples/review-project"
sys.path.insert(0, str(TOOLING))
from agsdl import archive as archive_tool
from agsdl import validate_path

PRESENTATION_PROJECT = TOOLING.parent / "examples/presentation-project"
HINT_FILE = "hosts/com.macro.desktop/presentation.json"


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.project = shutil.copytree(EXAMPLE, self.base / "project")
        self.archive = self.base / "project.agsdl"

    def cli(self, *args, ok=True, env=None):
        result = subprocess.run(
            [sys.executable, "-m", "agsdl.archive", *(str(arg) for arg in args)],
            cwd=TOOLING, env=env, text=True, capture_output=True,
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def pack(self, *args):
        self.cli("pack", self.project, self.archive, *args)

    def entries(self):
        with zipfile.ZipFile(self.archive) as archive:
            return {info.filename: archive.read(info) for info in archive.infolist()}

    def rewrite(self, change):
        with zipfile.ZipFile(self.archive) as archive:
            entries = [(info, archive.read(info)) for info in archive.infolist()]
        entries = change(entries)
        with zipfile.ZipFile(self.archive, "w") as archive:
            for info, data in entries:
                archive.writestr(info, data)

    def reject(self):
        destination = self.base / "rejected"
        self.cli("inspect", self.archive, ok=False)
        self.cli("unpack", self.archive, destination, ok=False)
        self.assertFalse(destination.exists())

    def test_reproducible_relocated_snapshot_and_inventory(self):
        self.pack()
        original = self.archive.read_bytes()
        second = self.base / "second.agsdl"
        self.cli("pack", self.project, second)
        self.assertEqual(second.read_bytes(), original)
        entries = self.entries()
        inventory = json.loads(entries["archive.json"])
        self.assertEqual(inventory["archiveFormat"], "agsdl-archive-1")
        self.assertNotIn("history", inventory)
        self.assertEqual(set(entries), {"archive.json"} | {
            "project/" + path for path in inventory["files"]})
        for path, metadata in inventory["files"].items():
            data = entries["project/" + path]
            self.assertEqual(metadata, {
                "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                "executable": bool((self.project / path).stat().st_mode & 0o111),
            })
        report = json.loads(self.cli("inspect", self.archive).stdout)
        self.assertEqual(report["requiredSecrets"], {"issues": ["ISSUES_TOKEN"]})
        self.assertEqual(report["inventory"], inventory)
        for module, expected in (("agsdl", "valid (0 errors"), ("agsdl.mermaid", "flowchart")):
            check = subprocess.run([sys.executable, "-m", module, str(self.archive)],
                                   cwd=TOOLING, text=True, capture_output=True, check=True)
            self.assertIn(expected, check.stdout)
        target = self.base / "relocated"
        self.cli("unpack", self.archive, target)
        for path in inventory["files"]:
            self.assertEqual((target / path).read_bytes(), (self.project / path).read_bytes())
        self.cli("unpack", self.archive, target, ok=False)
        self.assertEqual((target / "agsdl.json").read_bytes(), (self.project / "agsdl.json").read_bytes())

    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin",
                         "native exclusive rename fallback")
    def test_publication_on_volumes_without_hard_links(self):
        source = self.base / "ready"
        source.write_bytes(b"first")
        with mock.patch("agsdl.archive_publish.os.link",
                        side_effect=OSError(errno.EOPNOTSUPP, "hard links unavailable")):
            archive_tool.publish_new(source, self.archive)
            source.write_bytes(b"second")
            with self.assertRaises(FileExistsError):
                archive_tool.publish_new(source, self.archive)
        self.assertEqual(self.archive.read_bytes(), b"first")
        self.assertEqual(source.read_bytes(), b"second")

    def test_executable_metadata_survives_unpack_and_repack(self):
        # Include an authored file with the preferred local metadata name.
        manifest_path = self.project / "agsdl.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest["content"] = {"notes": {"uri": ".agsdl-executables"}}
        (self.project / ".agsdl-executables").write_bytes(b"Authored content")
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        self.pack()
        executable = "agents/reviewer/instructions.md"

        def mark_executable(entries):
            result = []
            for info, data in entries:
                if info.filename == "archive.json":
                    index = json.loads(data)
                    index["files"][executable]["executable"] = True
                    data = json.dumps(index).encode()
                result.append((info, data))
            return result

        self.rewrite(mark_executable)
        expected = json.loads(self.cli("inspect", self.archive).stdout)["contentSha256"]
        target = self.base / "restored"
        repacked = self.base / "repacked.agsdl"
        with mock.patch.object(archive_tool, "NATIVE_EXECUTABLE_BITS", False):
            archive_tool.unpack(self.archive, target)
            (target / executable).chmod(0o644)
            archive_tool.pack(target, repacked)
            manifest.pop("content")
            (target / "agsdl.json").write_text(json.dumps(manifest), encoding="utf-8")
            edited = self.base / "edited.agsdl"
            archive_tool.pack(target, edited)
            flags = archive_tool.inspect_archive(edited)["inventory"]["files"]
            self.assertTrue(flags[executable]["executable"])
        self.assertEqual((target / ".agsdl-executables").read_bytes(), b"Authored content")
        self.assertEqual(json.loads(self.cli("inspect", repacked).stdout)["contentSha256"], expected)

    def test_presentation_round_trip_without_git_or_host_decoder(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        original = (project / HINT_FILE).read_bytes()
        (project / HINT_FILE).with_name("local.json").write_bytes(b"local preferences")
        no_git = dict(os.environ, PATH=str(self.base / "empty-path"))
        self.cli("pack", project, self.archive, env=no_git)
        index = json.loads(self.cli("inspect", self.archive, env=no_git).stdout)["inventory"]
        self.assertEqual(index["archiveFormat"], "agsdl-archive-2")
        self.assertEqual(set(index["files"]), {"agsdl.json", HINT_FILE})
        self.assertEqual(index["files"][HINT_FILE], {
            "size": len(original), "sha256": hashlib.sha256(original).hexdigest(), "executable": False})
        relay = self.base / "relay"
        self.cli("unpack", self.archive, relay, env=no_git)
        second = self.base / "relayed.agsdl"
        self.cli("pack", relay, second, env=no_git)
        self.assertEqual(second.read_bytes(), self.archive.read_bytes())
        with archive_tool.open_archive(second) as received:
            path = received.root / received.presentation_files["com.macro.desktop"]
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(json.loads(path.read_bytes())["entryMessageHint"],
                             "Which change should the reviewer check?")
            manifest = json.loads((project / "agsdl.json").read_bytes())
            expected = {key: manifest[key] for key in ("contract", "id", "agents")}
            self.assertEqual(received.document, expected)

        self.rewrite(lambda entries: [(info, data.upper() if info.filename == "project/" + HINT_FILE else data)
                                      for info, data in entries])
        self.reject()

    @unittest.skipUnless(shutil.which("git"), "Git is required for history")
    def test_history_restores_each_revisions_presentation(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        manifest_path = project / "agsdl.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest["projectFormat"] = "agsdl-project-prototype-host-settings"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        original = (project / HINT_FILE).read_bytes()
        store = self.base / "versions.bundle"
        first = self.cli("version", project, store, "-m", "First hint").stdout.strip()
        manifest["projectFormat"] = "agsdl-project-2"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        updated = b'{"entryMessageHint":"Which release should the reviewer check?"}\n'
        (project / HINT_FILE).write_bytes(updated)
        self.cli("version", project, store, "-m", "Change only the hint")
        self.cli("pack", project, self.archive, "--history", store)
        restored = self.base / "restored"
        self.cli("unpack", self.archive, restored, "--with-history")
        self.assertEqual((restored / HINT_FILE).read_bytes(), updated)
        clone = self.base / "history"
        subprocess.run(["git", "clone", "-b", "versions", str(restored / ".agsdl-history.bundle"),
                        str(clone)], check=True, capture_output=True)
        old = subprocess.run(["git", "-C", str(clone), "show", f"{first}:{HINT_FILE}"],
                             check=True, capture_output=True)
        self.assertEqual(old.stdout, original)

        # A format 1 snapshot can still have format 2 and prototype ancestors.
        del manifest["presentationHosts"]
        manifest["projectFormat"] = "agsdl-project-1"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        self.cli("version", project, store, "-m", "Remove the presentation")
        mixed = self.base / "mixed.agsdl"
        self.cli("pack", project, mixed, "--history", store)
        index = json.loads(self.cli("inspect", mixed).stdout)["inventory"]
        self.assertEqual(index["archiveFormat"], "agsdl-archive-2")
        self.assertNotIn(HINT_FILE, index["files"])
        self.cli("unpack", mixed, self.base / "mixed", "--with-history")
        snapshot = self.base / "snapshot.agsdl"
        self.cli("pack", project, snapshot)
        self.assertEqual(archive_tool.inspect_archive(snapshot)["inventory"]["archiveFormat"],
                         "agsdl-archive-1")

    def test_reads_legacy_presentation_archive_and_reexports_with_format_2(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        manifest_path = project / "agsdl.json"
        manifest = json.loads(manifest_path.read_bytes())
        manifest["projectFormat"] = "agsdl-project-prototype-host-settings"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        self.cli("pack", project, self.archive)

        def change(entries):
            for info, data in entries:
                if info.filename == "archive.json":
                    index = json.loads(data)
                    index["archiveFormat"] = "agsdl-archive-prototype-host-settings"
                    data = json.dumps(index).encode()
                yield info, data

        self.rewrite(change)
        restored = self.base / "legacy"
        self.cli("unpack", self.archive, restored)
        repacked = self.base / "upgraded.agsdl"
        self.cli("pack", restored, repacked)
        index = archive_tool.inspect_archive(repacked)["inventory"]
        self.assertEqual(index["archiveFormat"], "agsdl-archive-2")
        self.assertEqual((restored / "agsdl.json").read_bytes(), manifest_path.read_bytes())
        self.assertEqual((restored / HINT_FILE).read_bytes(), (project / HINT_FILE).read_bytes())

    def test_reads_run_input_prototype_archive_and_reexports_with_format_2(self):
        project = self.base / "venue"
        project.mkdir()
        document = json.loads((TOOLING.parent / "examples/venue-input.json").read_bytes())
        manifest = {**document, "projectFormat": "agsdl-project-prototype-run-input",
                    "contract": "agsdl-prototype-run-input"}
        raw = json.dumps(manifest).encode()
        (project / "agsdl.json").write_bytes(raw)
        self.cli("pack", project, self.archive)

        def legacy_inventory(entries):
            for info, data in entries:
                if info.filename == "archive.json":
                    index = json.loads(data)
                    index["archiveFormat"] = "agsdl-archive-prototype-run-input"
                    data = json.dumps(index).encode()
                yield info, data

        self.rewrite(legacy_inventory)
        restored = self.base / "legacy"
        self.cli("unpack", self.archive, restored)
        self.assertEqual((restored / "agsdl.json").read_bytes(), raw)
        repacked = self.base / "repacked.agsdl"
        self.cli("pack", restored, repacked)
        self.assertEqual(archive_tool.inspect_archive(repacked)["inventory"]["archiveFormat"],
                         "agsdl-archive-2")

    @unittest.skipUnless(shutil.which("git"), "Git is required for history")
    def test_official_run_input_archive_preserves_prototype_history(self):
        project = self.base / "venue"
        project.mkdir()
        document = json.loads((TOOLING.parent / "examples/venue-input.json").read_bytes())
        manifest = project / "agsdl.json"
        prototype = json.dumps({**document, "projectFormat": "agsdl-project-prototype-run-input",
                                "contract": "agsdl-prototype-run-input"}).encode()
        manifest.write_bytes(prototype)
        store = self.base / "venue.bundle"
        first = self.cli("version", project, store, "-m", "Prototype").stdout.strip()
        official = json.dumps({**document, "projectFormat": "agsdl-project-2"}).encode()
        manifest.write_bytes(official)
        self.cli("version", project, store, "-m", "Official contract")
        self.cli("pack", project, self.archive, "--history", store)

        restored = self.base / "restored"
        self.cli("unpack", self.archive, restored, "--with-history")
        self.assertEqual((restored / "agsdl.json").read_bytes(), official)
        clone = self.base / "history"
        subprocess.run(["git", "clone", "-b", "versions", str(restored / ".agsdl-history.bundle"),
                        str(clone)], check=True, capture_output=True)
        old = subprocess.run(["git", "-C", str(clone), "show", f"{first}:agsdl.json"],
                             check=True, capture_output=True)
        self.assertEqual(old.stdout, prototype)

    @unittest.skipUnless(shutil.which("git"), "Git is required for history")
    def test_wait_project_preserves_the_pre_wait_revision(self):
        project = self.base / "wait"
        project.mkdir()
        manifest = project / "agsdl.json"
        flow = project / "flow.json"
        document = json.loads((TOOLING.parent / "examples/delayed-check.json").read_bytes())
        steps = document.pop("flow")
        document.update(projectFormat="agsdl-project-2", flow={"file": "flow.json"})
        manifest.write_text(json.dumps({**document, "contract": "agsdl-0.5.0"}), encoding="utf-8")
        flow.write_text(json.dumps(steps), encoding="utf-8")
        self.assertFalse(validate_path(project).valid)
        previous = json.loads(flow.read_bytes())
        del previous["steps"]["wait"]
        previous["steps"]["send"]["next"] = ["followUp", "review"]
        flow.write_text(json.dumps(previous), encoding="utf-8")
        store = self.base / "wait.bundle"
        first = self.cli("version", project, store, "-m", "Immediate check").stdout.strip()
        original = {file.name: file.read_bytes() for file in (manifest, flow)}
        manifest.write_text(json.dumps(document), encoding="utf-8")
        flow.write_text(json.dumps(steps), encoding="utf-8")
        self.cli("version", project, store, "-m", "Delay check")
        for history in (False, True):
            target = self.base / ("history" if history else "snapshot")
            output = target.with_suffix(".agsdl")
            self.cli("pack", project, output, *(["--history", store] if history else []))
            self.cli("unpack", output, target, *(["--with-history"] if history else []))
            for file in (manifest, flow):
                self.assertEqual((target / file.name).read_bytes(), file.read_bytes())
        clone = self.base / "clone"
        subprocess.run(["git", "clone", "-b", "versions", str(target / ".agsdl-history.bundle"),
                        str(clone)], check=True, capture_output=True)
        for name, data in original.items():
            self.assertEqual(subprocess.check_output(
                ["git", "-C", str(clone), "show", f"{first}:{name}"]), data)

    def test_project_2_without_presentation_can_use_hosts_as_input(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        manifest_path = project / "agsdl.json"
        manifest = json.loads(manifest_path.read_bytes())
        del manifest["presentationHosts"]
        manifest["content"] = {"hint": {"uri": HINT_FILE}}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        self.cli("pack", project, self.archive)
        self.assertEqual(archive_tool.inspect_archive(self.archive)["inventory"]["archiveFormat"],
                         "agsdl-archive-2")

    def test_presentation_is_separate_from_project_inputs(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        manifest_path = project / "agsdl.json"
        manifest = json.loads(manifest_path.read_bytes())
        for change in ({"projectFormat": "agsdl-project-1"}, {"presentationHosts": ["../local"]},
                       {"presentationHosts": ["org.missing"]}, {"content": {"hint": {"uri": HINT_FILE}}}):
            with self.subTest(change=change):
                manifest_path.write_text(json.dumps({**manifest, **change}), encoding="utf-8")
                self.cli("pack", project, self.archive, ok=False)
                self.assertFalse(self.archive.exists())

    def test_presentation_host_must_be_portable_before_opening_its_file(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        entry = project / "agsdl.json"
        manifest = json.loads(entry.read_bytes())
        manifest["presentationHosts"] = ["aux.example"]
        entry.write_text(json.dumps(manifest), encoding="utf-8")
        for path in (project, entry):
            with self.subTest(path=path):
                report = validate_path(path)
                self.assertFalse(report.valid)
                self.assertIn("invalid portable path", report.diagnostics[0]["message"])
        self.assertIn("invalid portable path", self.cli("pack", project, self.archive, ok=False).stderr)

    def test_presentation_inventory_rejects_executable_mode_and_format_mismatch(self):
        project = shutil.copytree(PRESENTATION_PROJECT, self.base / "presentation")
        for field in ("executable", "archiveFormat"):
            with self.subTest(field=field):
                self.cli("pack", project, self.archive)
                def change(entries):
                    for info, data in entries:
                        if info.filename == "archive.json":
                            index = json.loads(data)
                            if field == "executable":
                                index["files"][HINT_FILE][field] = True
                            else:
                                index[field] = "agsdl-archive-1"
                            data = json.dumps(index).encode()
                        yield info, data
                self.rewrite(change)
                self.reject()
                self.archive.unlink()

    def test_only_declared_files_and_complete_skill_directory(self):
        manifest_path = self.project / "agsdl.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["skills"] = {"review": {"uri": "skills/review/SKILL.md"}}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        skill = self.project / "skills/review"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("Review.", encoding="utf-8")
        (skill / "helper.txt").write_text("Included", encoding="utf-8")
        for name in ("notes.txt", "agents/reviewer/extra.txt", ".env", ".git/config",
                     ".agsdl-history.bundle", "skills/other/SKILL.md"):
            path = self.project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Excluded", encoding="utf-8")
        self.pack()
        files = set(json.loads(self.entries()["archive.json"])["files"])
        self.assertIn("skills/review/SKILL.md", files)
        self.assertIn("skills/review/helper.txt", files)
        for name in ("notes.txt", "agents/reviewer/extra.txt", ".env", ".git/config",
                     ".agsdl-history.bundle", "skills/other/SKILL.md"):
            self.assertNotIn(name, files)

    def test_corrupt_inventory_and_unexpected_members_are_rejected(self):
        def alter_inventory(field, value):
            def change(entries):
                result = []
                for info, data in entries:
                    if info.filename == "archive.json":
                        manifest = json.loads(data)
                        first = next(iter(manifest["files"]))
                        manifest["files"][first][field] = value
                        data = json.dumps(manifest).encode()
                    result.append((info, data))
                return result
            return change

        for field, value in (("size", 999999), ("sha256", "0" * 64), ("executable", "yes")):
            with self.subTest(field=field):
                self.archive.unlink(missing_ok=True)
                self.pack()
                self.rewrite(alter_inventory(field, value))
                self.reject()
        for name in ("extra", "project/unexpected", "project/../escape", "/absolute",
                     "project/evil\\name"):
            with self.subTest(name=name):
                self.archive.unlink(missing_ok=True)
                self.pack()
                self.rewrite(lambda entries: entries + [(name, b"unexpected")])
                self.reject()
        self.archive.unlink(missing_ok=True)
        self.pack()
        with self.assertWarns(UserWarning):
            self.rewrite(lambda entries: entries + [("archive.json", b"{}")])
        self.reject()
        for name in ("../escape", "/absolute", "evil\\name"):
            with self.subTest(inventory_path=name):
                self.archive.unlink(missing_ok=True)
                self.pack()
                def unsafe_path(entries):
                    changed = []
                    for info, data in entries:
                        if info.filename == "archive.json":
                            manifest = json.loads(data)
                            manifest["files"][name] = {
                                "size": 1, "sha256": hashlib.sha256(b"x").hexdigest(),
                                "executable": False,
                            }
                            data = json.dumps(manifest).encode()
                        changed.append((info, data))
                    return changed + [("project/" + name, b"x")]
                self.rewrite(unsafe_path)
                self.reject()

    def test_symlink_member_is_rejected(self):
        self.pack()
        def change(entries):
            result = []
            for info, data in entries:
                if info.filename.startswith("project/"):
                    info.create_system = 3
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    result.append((info, data))
                    return result + entries[len(result):]
                result.append((info, data))
            self.fail("archive has no project file")
        self.rewrite(change)
        self.reject()

    @unittest.skipUnless(shutil.which("git"), "Git is required for history")
    def test_offline_history_and_branch(self):
        store = self.base / "versions.bundle"
        content = self.project / "agents/reviewer/instructions.md"
        commits = []
        for number in range(1, 4):
            content.write_text(f"Version {number}\n", encoding="utf-8")
            self.cli("version", self.project, store, "-m", f"Version {number}")
            heads = subprocess.run(["git", "bundle", "list-heads", str(store)],
                                   capture_output=True, text=True, check=True).stdout
            commits.append(heads.split()[0])
        self.pack("--history", store)
        entries = self.entries()
        history = json.loads(entries["archive.json"])["history"]
        self.assertEqual(history, {"commit": commits[2], "size": len(entries["history.bundle"]),
                                   "sha256": hashlib.sha256(entries["history.bundle"]).hexdigest()})
        target = self.base / "restored"
        self.cli("unpack", self.archive, target, "--with-history")
        restored = target / ".agsdl-history.bundle"
        self.assertEqual(restored.read_bytes(), entries["history.bundle"])
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(restored.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(self.archive.stat().st_mode), 0o600)
        clone = self.base / "clone"
        subprocess.run(["git", "clone", "-b", "versions", str(restored), str(clone)],
                       capture_output=True, check=True)
        log = subprocess.run(["git", "-C", str(clone), "log", "--format=%s"],
                             capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertEqual(log, ["Version 3", "Version 2", "Version 1"])
        shown = subprocess.run(["git", "-C", str(clone), "show",
                                commits[0] + ":agents/reviewer/instructions.md"],
                               capture_output=True, text=True, check=True).stdout
        self.assertEqual(shown, "Version 1\n")
        subprocess.run(["git", "-C", str(clone), "checkout", "--detach", commits[1]],
                       capture_output=True, check=True)
        self.assertEqual((clone / "agents/reviewer/instructions.md").read_text(), "Version 2\n")
        branch = self.base / "branch.bundle"
        content.write_text("Alternative\n", encoding="utf-8")
        self.cli("version", self.project, restored, "-m", "Alternative", "--parent", commits[0],
                 "--fork", branch)
        self.assertEqual(restored.read_bytes(), entries["history.bundle"])
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(restored.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(self.archive.stat().st_mode), 0o600)
        branch_clone = self.base / "branch-clone"
        subprocess.run(["git", "clone", "-b", "versions", str(branch), str(branch_clone)],
                       capture_output=True, check=True)
        log = subprocess.run(["git", "-C", str(branch_clone), "log", "--format=%s"],
                             capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertEqual(log, ["Alternative", "Version 1"])
        self.assertEqual((branch_clone / "agents/reviewer/instructions.md").read_text(), "Alternative\n")

        # Snapshot operations do not need Git, even when an archive carries history.
        no_git = dict(os.environ, PATH=str(self.base / "empty-path"))
        self.cli("inspect", self.archive, env=no_git)
        snapshot = self.base / "snapshot-only"
        self.cli("unpack", self.archive, snapshot, env=no_git)
        self.assertFalse((snapshot / ".agsdl-history.bundle").exists())
        self.assertEqual((snapshot / "agents/reviewer/instructions.md").read_text(), "Version 3\n")
        other = self.base / "without-git.agsdl"
        self.cli("pack", snapshot, other, env=no_git)


if __name__ == "__main__":
    unittest.main()
