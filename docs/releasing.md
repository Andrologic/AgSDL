# Releasing AgSDL

A distribution tag identifies the tools, schemas and specifications shipped
together. The language edition identifies the contract a host executes.
Project and archive formats have their own markers. For example, distribution
`v0.5.0` ships `agsdl-0.4.0`, `agsdl-project-1` and `agsdl-archive-1`.

Starting with 0.7.0, match the distribution and language versions for
each new language edition. Use patch releases for tool fixes that keep
the same contract. Keep project, archive and module versions independent.

1. Create a release branch from the latest `main`.
2. Update the distribution and language status in `README.md`,
   `spec/README.md` and `AGENTS.md`. Add a dated section to `CHANGELOG.md`.
   Date the changelog of each harness module that ships a new version.
3. Give new or revised schemas a canonical `$id` at the new tag. Keep the
   published IDs of unchanged schemas. Check that the document schema URI
   in `spec/document.md` and `docs/quickstart.md` matches the language edition.
4. Run `./scripts/check.sh`. For a distribution that ships packaging changes,
   pack and restore the example project both with and without Git history.
5. Open a pull request to `main`. The [release maintainer](../GOVERNANCE.md#responsibilities)
   records the proposed tag, language contract, project and archive markers
   and module versions. List tested revisions, comparison results, known
   limits and untested capabilities. Link any qualification decisions and
   resolve appeals affecting the release. For 1.0, link evidence for each
   [success condition](scope.md#success-condition), including a separate
   [independence review](../GOVERNANCE.md#independence-evidence).
6. Merge after review and passing checks. The release maintainer tags the
   resulting commit on `main` as `vX.Y.Z`, pushes the tag and publishes a
   GitHub release with the changelog section and links to the review evidence.
7. Verify that each canonical schema URI resolves to the shipped schema and
   that relative schema references resolve from the tag.

Published tags are immutable. Ship corrections in a subsequent release.
