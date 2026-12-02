# Versioned host presentation files

Experiment for [issue #32](https://github.com/Andrologic/AgSDL/issues/32).
The [sample project](../../examples/prototypes/presentation-project/agsdl.json)
uses Macro's `entryMessageHint` to ask the operator which change to review.
Macro stores this field with other settings and identifies it among the
settings omitted on export. The example uses its desktop application ID.
[Macro settings](https://github.com/Andrologic/Macro/blob/53dcfcd635b64b0d0b21953e0d01fd60ae9bee76/src-tauri/src/architect_library/editor_document.rs) ·
[Export dialog](https://github.com/Andrologic/Macro/blob/53dcfcd635b64b0d0b21953e0d01fd60ae9bee76/src/components/architect/ArchitectExportDialog.tsx)

## What travels

The experimental project marker is `agsdl-project-prototype-host-settings`.
Its manifest lists one to 64 distinct application IDs in `presentationHosts`.
Each uses the lowercase, dotted [ID syntax](../../schema/prototypes/presentation-hosts.schema.json)
and must form a portable directory name. For each ID, the project declares
exactly one regular file, `hosts/<id>/presentation.json`. Files beside it
are local. The project reader exposes the declared paths separately from the
assembled AgSDL document. The resolved manifest and all project inputs must
be outside the top-level `hosts/` directory.

The application selects the display fields it exports and validates them
when importing its own file. For Macro, the fixture selects only the hint.
Copying its entire settings record would also copy launch and working-folder
choices. Secret values, absolute local paths and execution settings do not
belong in this export. The generic reader cannot classify the contents of
an unknown application's file. It copies the bytes without interpreting them.
An application ID names a file format and does not authenticate its contents.

## Exchange and history

Each presentation file travels under `project/hosts/` in the ZIP and occupies
the same relative path in each Git tree. Its ordinary inventory entry binds
its size and SHA-256. The executable flag must be false, including in older
commits. A changed hint changes the snapshot fingerprint. It has no effect on
the assembled agent definition.

This layout tries the issue's project-declaration option. An area at the
root of the ZIP would carry the current hint, but Git's existing version
trees include only files selected by each revision's project. A ZIP-only
area would need a second mechanism to bind old hints to their revisions.
The declaration reuses Git checkout and the existing per-revision selection
check. Its cost is an edit to the project manifest when an author first
shares settings for an application. A project that already uses the
top-level `hosts/` directory for agent inputs would have to move them
before opting into this layout.

The writer uses `agsdl-archive-prototype-host-settings` if either the
snapshot or any included Git revision uses the experimental project format.
This includes a published-format snapshot whose history contains an older
hint. Snapshot-only export of that published project still uses archive
format 1. Readers of the published formats reject the experimental markers.

## Try the exchange

Run these commands from the repository root on the prototype branch:

```sh
export PYTHONPATH=tooling
work=$(mktemp -d)
cp -R examples/prototypes/presentation-project "$work/project"
python3 -m agsdl.archive pack "$work/project" "$work/shared.agsdl"
python3 -m agsdl.archive unpack "$work/shared.agsdl" "$work/relay"
python3 -m agsdl.archive pack "$work/relay" "$work/relayed.agsdl"
cmp "$work/shared.agsdl" "$work/relayed.agsdl"
```

The [archive tests](../../tooling/tests/test_archive.py) run this exchange
without Git. A second test records two revisions that differ only in the
hint, unpacks the archive with its history and reads the first hint from the
restored bundle. Both use the reference tools. Adoption still needs an
export and import in Macro through its Argentic reader.
