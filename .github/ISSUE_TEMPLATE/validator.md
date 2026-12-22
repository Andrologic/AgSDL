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

Which authors, tools or models did the implementations share? What could
each author see before the first comparison? Give the reviewer the original
feedback, revisions before and after it and any rules learned outside the
specification. Keep private material out of public issues.

## Reproduction

Pin the AgSDL revision and the two conformance modules. Include exact commands
and links to both sets of reports. Give case totals and list missing cases,
failed expectations, contract and join differences and diagnostic location
differences. Explain any limits. For additional inputs, give reproducers
and separate conflicting verdicts from differences in secondary diagnostics.

## Separate review

The reviewer completes this section after inspecting both implementations
and repeating the comparison. If no eligible reviewer is available, state
which review is missing and leave the decision open.

- Reviewer, date, prior involvement and conflicts
- Revisions checked and results reproduced
- Decision and scope (qualified, rejected or deferred)
- Reasons, objections, dissent and any linked appeal
