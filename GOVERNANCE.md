# Governance

AgSDL is in incubation. Its maintainers decide changes through reviewed pull
requests.

A change of meaning requires:

1. an issue describing the problem;
2. enough review time to examine its consequences for documents, harness
   modules and implementations;
3. an explicit maintainer decision, recorded in
   [decisions](docs/decisions/README.md) when the change is significant;
4. the matching updates to the specification, schema, validator, conformance
   cases and examples, in the same pull request.

Before a stable 1.0 release, the project will define a broader governance
model: maintainership, decision rules, versioning authority and appeals.
Licensing and contributions are settled in
[decision 0017](docs/decisions/0017-licensing-and-contributions.md).

## Independence evidence

For a conformance claim, name the authors, upstream revisions, shared
libraries and generated components. Identify who implemented document
checking, route selection and execution. Record which parts were ported
or derived, including translations through an intermediate language.

- Two user interfaces around one runtime count as one engine. Identify
  the host integrations separately, including what each admits.
- For a separate engine, show that it determines transitions and selects
  messages itself. Replaying a trace or invoking the other host does not
  demonstrate that.
- For an independent validator, show that the semantic checks were written
  independently from the specification. Sharing public schemas, fixtures
  and ordinary JSON libraries is compatible with that claim. Translating
  another validator's semantic checks is evidence of a shared implementation.
- Compare the complete static corpus and [host witnesses](conformance/profiles/README.md)
  on pinned revisions. Publish exclusions and untested capabilities. Passing
  a subset establishes only the observations actually compared.

These criteria describe evidence to present for review. Qualification
and release decisions remain with the maintainers.

## Proposed review and release rules

The following procedure is proposed for maintainer review. It grants no
release authority and appoints no maintainers.

| Responsibility | Proposed decision and record |
| --- | --- |
| Language and fixtures | A maintainer other than the author reviews the semantic change, objections, migration cost and matching expectations. Record the rationale with the decision. |
| Harness modules | Identify a reviewer for each module in its change. Require dated evidence, supported versions, enforcement assumptions and a changelog entry. Withdraw unsupported claims when evidence expires. |
| Hosts | Host maintainers publish their admission profile, adapter requirements and test evidence. A host-specific extension needs a distinct profile. |
| Versioning | The designated release maintainer records the approved distribution, language marker, module versions and project and archive formats separately. Preserve prior tags and publish the comparison results and known limitations with each release. |
| Appeal | Reopen the issue with a reproducer and the disputed rule. Request review by a maintainer outside the original decision. Record the outcome and dissent before relying on a contested result for release. |
