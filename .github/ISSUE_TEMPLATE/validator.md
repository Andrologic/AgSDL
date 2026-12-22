---
name: Independent validator review
about: Request a decision on a specific pair of static validators.
---

For a possible false permission guarantee, use the [private reporting
channel](https://github.com/Andrologic/AgSDL/security/advisories/new).

## Claim

Which validators, commits, editions and profiles does this request cover?
Who implemented each semantic checker? Link source and build instructions.

## Provenance

Describe how each checker was developed. Identify upstream code, translations,
shared dependencies, generated components and their inputs. Distinguish shared
public schemas and test data from shared semantic checks.

## Reproduction

Pin the AgSDL revision and the two conformance modules. Include exact commands
and links to both sets of reports. Give case totals and list missing cases,
failed expectations, contract and join differences and diagnostic location
differences. Explain any limits.

## Separate review

The reviewer completes this section after inspecting both implementations
and repeating the comparison.

- Reviewer, date, prior involvement and conflicts
- Revisions checked and results reproduced
- Decision and scope (qualified, rejected or deferred)
- Reasons, objections, dissent and any linked appeal
