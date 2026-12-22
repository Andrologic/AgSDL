# Security

A validator checks declared permissions against the modules it knows.
An unsupported `deny` or `ask` is an error. When a module is missing,
`HARNESS_UNVERIFIED` leaves the agent's enforcement unverified even if the
document is valid. The host must check the actual harness, its configuration
and the effective workspace and tool permissions before granting access.

## What to report privately

- The reference validator accepts a document whose permissions the harness
  cannot enforce, or one that the specification makes invalid.
- A harness module declares an enforcement, such as `sandbox` or `harness`,
  that the harness does not provide, or that can be bypassed.
- The specification or the schema lets a message, a prompt or a result widen
  an agent's permissions.

Report these through GitHub's
[private vulnerability reporting](https://github.com/Andrologic/AgSDL/security/advisories/new).
Do not open a public issue. Give the document, the harness and its version,
and what the agent could do.

Other defects, such as a wrong diagnostic message or a broken example, are
ordinary issues.

## Supported versions

Only the current edition, in the default branch, receives fixes. Earlier
editions stay available from their tags, unchanged.
