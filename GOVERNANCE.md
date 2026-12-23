# Governance

AgSDL is in incubation. Maintainers decide changes through reviewed pull
requests. The [specification](spec/README.md) defines the language.
[Decision 0017](docs/decisions/0017-licensing-and-contributions.md) covers
licensing, the AgSDL name and contributions.

## Responsibilities

[Oscar Lahaie](https://github.com/OscarLahaie) is the maintainer responsible
for the four bundled harness modules and for releases.

| Scope | Accountable maintainer | Responsibility |
| --- | --- | --- |
| [Codex](harnesses/codex/module.json) | Oscar Lahaie | Support claims, version range and enforcement evidence |
| [Claude Code](harnesses/claude-code/module.json) | Oscar Lahaie | Support claims, version range and enforcement evidence |
| [opencode](harnesses/opencode/module.json) | Oscar Lahaie | Support claims, version range and enforcement evidence |
| [pi](harnesses/pi/module.json) | Oscar Lahaie | Support claims, version range and enforcement evidence |
| [Releases](docs/releasing.md) | Oscar Lahaie | Version choices, release evidence, tags and publication |

The [review assignments](.github/CODEOWNERS) route changes to the responsible
maintainer. A review request alone grants no approval or repository access.
For a new module, handover or change of release authority, record the scope
and the incoming maintainer's acceptance in a reviewed pull request. Update
this table and the review assignments together.

Host maintainers own their admission profiles, adapters, extensions and
execution evidence. A host-specific extension needs a distinct profile.

## Decisions

Use the [contribution process](CONTRIBUTING.md). For routine fixes, the
maintainer records the decision in the pull request after review and checks.
For a change of meaning, open an issue first. Allow time to examine effects
on existing documents, harnesses and implementations. A maintainer other
than the author reviews the change, migration cost and objections.

Before 1.0, while the project has a single maintainer, that maintainer
may explicitly accept a language change after two independent automated
reviews and passing repository checks. Document the reviews, the findings
and their resolution, the conformance evidence and the revision checked.
Record the maintainer's own approval separately. The exception ends when
a second maintainer joins or the project reaches 1.0, whichever comes first.
It does not apply to validator qualification or appeals.

If the required review is missing, keep the proposal open and out of
releases. Record the missing evidence and questions to resolve.

Record the decision maker, date, outcome, reasons and unresolved objections
in the issue or pull request. If the change is deferred, say what evidence
would resolve it. A significant design choice also needs a
[decision record](docs/decisions/README.md). Update the specification,
schema, reference validator, conformance cases and examples together.
Silence or passing tests alone cannot settle a disputed rule.

For a module change, the responsible maintainer checks dated sources,
covered versions and enforcement assumptions. Identify the reviewer and
record the evidence in the pull request. Narrow or withdraw unsupported
claims. Follow the [module update procedure](harnesses/README.md#updating-a-module).
Report a possible false permission guarantee [privately](SECURITY.md).

## Versions and releases

The release maintainer records the distribution tag, language contract,
project and archive markers, and each module version in the release review.
A distribution can ship an existing language edition. Changes to meaning
require a language decision before release. Apply the
[module version rules](spec/harnesses.md#modules-and-versions) independently
of the distribution. A module change that can invalidate a previously valid
document requires a major module version.

Follow the [release checklist](docs/releasing.md). Publish the tested
revisions, comparison results, limitations and any qualification decisions
with the release. Preserve published tags. Correct them through a later
release. Check the [1.0 criteria](docs/scope.md#success-condition) before
claiming that milestone.

## Independence evidence

A [validator review](.github/ISSUE_TEMPLATE/validator.md) covers a named pair
of implementations, revisions and editions. Supply the following evidence.

1. Name the authors and identify the origin of each semantic checker.
   List imports, upstream revisions, translations, shared libraries,
   generated components and the inputs used to generate them.
   Disclose shared authors, tools or models, prior access to either
   implementation and any exposure to test results. Preserve revisions
   before and after each round of feedback. Give the reviewer the exact
   feedback and identify any rules supplied outside the specification.
2. Show that each implementation derived its semantic checks from the
   specification independently. Sharing public schemas, fixtures and
   ordinary JSON libraries is compatible with independence. A port,
   including a translation through another language, shares its source's
   lineage. Two wrappers around one checker count once.
3. Pin the corpus and modules. Keep both sets of reports and the commands
   needed to reproduce them. [Compare every static case](conformance/README.md#compare-validator-reports)
   without exclusions. Both validators must meet the case expectations.
   Explain any contract, join or diagnostic location differences separately.
   For additional comparisons, distinguish differences in validity from
   additional diagnostics on rejected documents. Keep the inputs and
   reduce disagreements to regression cases where the text settles them.
4. Name a reviewer who took no part in implementing either validator
   or directing its corrections. Disclose any shared authorship or tools
   that could affect the review.
   The reviewer checks provenance, repeats the comparison and records
   the evidence, conflicts of interest, reasons and any dissent. Record
   an explicit outcome of qualified, rejected or deferred. Without this
   separate review, the pair remains unqualified. If no eligible reviewer
   is available, keep the request open and record which review is missing.

The release maintainer cites the decision for the reviewed scope only.
Recheck changed implementations or corpus revisions before relying on them.
A passing comparison cannot establish independence by itself.

Report [host execution](conformance/profiles/README.md) separately, with
admission limits, exclusions and untested capabilities. Two interfaces to
one runtime count as one engine. A separate engine determines transitions
and selects messages itself. Replaying a trace or invoking another host
cannot demonstrate that.

## Appeals

Anyone can challenge a decision by reopening the issue or filing a linked
one. Identify the decision, disputed rule, evidence and requested outcome.
Include a minimal reproducer where possible. Keep sensitive permission
reports in the [private channel](SECURITY.md) throughout review.

A maintainer names a reviewer outside the original decision and the
disputed work. That reviewer examines both positions and records whether
to uphold, revise or defer the decision, with reasons and dissent. Link the
outcome to the original record and make any corrections by reviewed pull
request. If no eligible reviewer is available, leave the appeal open.
Do not rely on the disputed result for a release until it is resolved.
