"""Regression tests for the static corpus comparison command."""

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts" / "compare-validators.py"


class CompareValidatorsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = [
            path.relative_to(ROOT).as_posix()
            for suite in ("conformance", "conformance/0.5.0", "conformance/0.6.0")
            for path in (ROOT / suite / "cases").glob("*.json")
        ]
        result = subprocess.run(
            [sys.executable, "-m", "agsdl", "--modules", "conformance/modules", "--json", *names],
            cwd=ROOT,
            env=dict(os.environ, PYTHONPATH=str(ROOT / "tooling")),
            capture_output=True,
        )
        if result.returncode != 1:  # The corpus includes invalid documents.
            raise RuntimeError(result.stderr)
        cls.reports = json.loads(result.stdout)

    def compare(self, right, status, left=None):
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / "left.json", Path(directory) / "right.json"
            a.write_text(json.dumps(self.reports if left is None else left), encoding="utf-8")
            b.write_text(right if isinstance(right, str) else json.dumps(right), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(CHECKER), str(a), str(b)], capture_output=True,
            )
        self.assertEqual(result.returncode, status, (result.stderr, result.stdout))
        if status == 2:
            return result.stderr.decode()
        return json.loads(result.stdout)

    def test_equal_but_incorrect_reports_fail_both_sides(self):
        reports = copy.deepcopy(self.reports)
        case = "conformance/0.5.0/cases/extension-true.json"
        reports[case].update(valid=True, diagnostics=[])
        result = self.compare(reports, 1, left=reports)
        self.assertEqual(result["expectationFailures"], {"left": [case], "right": [case]})

    def test_paths_and_repeated_codes_do_not_change_the_verdict(self):
        reports = copy.deepcopy(self.reports)
        case = "conformance/cases/approximate-support.json"
        diagnostics = reports[case]["diagnostics"]
        diagnostics.append(dict(diagnostics[0], path="/other", message="different wording"))
        result = self.compare(reports, 0)
        self.assertEqual(result["cases"], len(reports))
        self.assertEqual(result["diagnosticLocationDifferences"], [case])

    def test_missing_warning_and_wrong_verdict_fail_only_one_side(self):
        reports = copy.deepcopy(self.reports)
        warning = "conformance/cases/approximate-support.json"
        valid = "conformance/cases/agents-only.json"
        reports[warning]["diagnostics"] = []
        reports[valid]["valid"] = False
        result = self.compare(reports, 1)
        self.assertEqual(result["expectationFailures"], {"left": [], "right": [valid, warning]})

    def test_report_differences_are_separate_from_corpus_failures(self):
        reports = copy.deepcopy(self.reports)
        case = "conformance/cases/parallel-join.json"
        reports[case].update(contract="agsdl-0.5.0", joins={})
        result = self.compare(reports, 1)
        self.assertEqual(result["reportDifferences"], {"contract": [case], "joins": [case]})
        self.assertEqual(result["expectationFailures"], {"left": [], "right": []})

    def test_incomplete_ambiguous_or_malformed_input_is_rejected(self):
        reports = copy.deepcopy(self.reports)
        case = "conformance/cases/parallel-join.json"
        report = reports.pop(case)
        self.assertIn(case, self.compare(reports, 2))
        reports[case] = dict(report, valid=1)
        self.assertIn(case, self.compare(reports, 2))
        self.assertIn("duplicate JSON key", self.compare('{"a": {}, "a": {}}', 2))


if __name__ == "__main__":
    unittest.main()
