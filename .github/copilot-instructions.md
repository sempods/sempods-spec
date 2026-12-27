# GitHub Copilot instructions

The canonical guidance is the root [`AGENTS.md`](../AGENTS.md), reached through the shared hub
[`docs/agents/ai-instructions.md`](../docs/agents/ai-instructions.md). Read both when you can follow
a link.

Copilot Chat loads this file in isolation, so the minimum is repeated below. It is a **subset** —
`AGENTS.md` is the source of truth, and this file is updated after it, never instead of it. The
registered duplication is listed in the hub under "Auto-injection constraints".

## What this repository is

The **specification** of sempods: an open standard for self-hosted "semantic pods" — a pod is an
isolated tenant holding RDF, reachable over HTTP, usable by many apps. The Kotlin/JVM reference
implementation is a different repository, `sempods/sempods-kotlin`.

The normative chapters have OpenAPI and vocabulary views. Repository checks and the site renderer
have bounded roles described in [repository checks](../docs/guides/repository-checks.md).

## What decides here

**This specification decides.** An implementation that disagrees with the revision it claims to
satisfy has a defect, including the reference implementation. The reference implementation may lag;
a companion implementation PR is not a prerequisite. Record remaining work, normally in a linked
issue, under [Implementation follow-up](../GOVERNANCE.md#implementation-follow-up).

An identifier may still be deleted, renumbered, or come to mean something else within the window
[`GOVERNANCE.md`](../GOVERNANCE.md) defines.

## Non-negotiable invariants

These bind the current specification, not only implementations of it. An explicit maintainer
request may open a non-normative proposal identifying the affected invariants and replacement guarantees.
Merging the proposal does not change the contract; adoption requires a normative pull request under
[`GOVERNANCE.md`](../GOVERNANCE.md#how-a-change-is-made), updating requirements, invariants and
contract views together.

1. Every statement belongs to exactly one **context** (named graph).
2. Read sandbox: a request reads only contexts it has read rights for.
3. Write sandbox: a request writes only into contexts it has write rights for. Deleting a context
   through the lifecycle is administration under `manage**`, not a write.
4. A CRUD write targets exactly one context: the one it names, or else the caller's default
   context. A named context is never replaced by another.
5. Pods are isolated by default. No cross-pod access without a spec-defined sync mechanism.
6. Prefer explicit specification plus conformance tests over clever query rewriting.

Sandboxing is enforced server-side; client-supplied `FROM` / `FROM NAMED` is never trusted. Errors
are deterministic HTTP status codes. A requirement that leaks context topology is a defect; within a
caller's `manage**` reach, the registry shows a context and its description, never its statements. The
catalogue names a context to a caller that may write it, without its description.

A **grant** says what someone may do with a context. The pod keeps grants on its server. There are
five permissions: `read`, `read**`, `write`, `write**` and `manage**`. None includes another action:
writing gives no reading. A grant names a context or, for pod-wide `read**` and `manage**`, the
context namespace. It is written `<anchor>#<permission>`, for example
`notes#read`. An access token never contains a grant. It carries feature scopes such as
`public-read` instead.

## Requirement IDs

Every sempods-authored obligation carries one, and it is permanent:

```markdown
<a id="SPS-CRUD-011"></a>
**`SPS-CRUD-011`** — A write request MUST name exactly one context …
```

- Format `SPS-<AREA>-<NNN>`. Areas: `CTX`, `GRANT`, `AUTH`, `CRUD`, `SPARQL`, `FIND` (core);
  `OIDC`, `MEDIA`, `MCP` (modules).
- **Never reused, never renumbered, never deleted.** A requirement that is no longer wanted is
  marked *withdrawn*, keeps its ID and its original text, and names its successor. IDs are cited in
  conformance suites and in other people's test reports. One exception, live today: while
  `GOVERNANCE.md`'s window is open a requirement may be deleted and identifiers renumbered, and one
  a later requirement has swallowed whole is deleted rather than withdrawn. It states what closes
  the window, and it closes for good.
- RFC 2119 as clarified by RFC 8174: only the uppercase keywords bind. Name the actor — "the server
  MUST…", not "it MUST be…".
- Inherited obligations from explicitly incorporated standards keep their standard's identifiers;
  informative references create no obligations. sempods-authored obligations require SPS IDs.

Full rules: [`docs/agents/spec-authoring.md`](../docs/agents/spec-authoring.md).

## Writing rules

- **Name the standard; do not re-explain it.** A chapter says which RFC it profiles and specifies
  the deviation. Restating RFC 9110 is how a specification becomes long and wrong.
- **No stub chapters.** A chapter exists when it is written; until then it is a row with a status in
  `spec/README.md`.
- **Reasoning belongs in a guide or proposal.** Keep obligations distinct from justification.
- Every PR updates affected documentation and records checks and completion evidence in the
  applicable work record, or a specific documentation no-change reason. Follow
  [Issue planning](../docs/agents/documentation-strategy.md#issue-planning), including its bot and
  private-security boundaries. Partial PRs leave unfinished issues open.

Full rules: [`docs/agents/documentation-strategy.md`](../docs/agents/documentation-strategy.md).
To review documentation — a change, a pull request or a path — follow
[`docs/agents/doc-review.md`](../docs/agents/doc-review.md).

## Checks

Follow [repository checks](../docs/guides/repository-checks.md#before-requesting-review), including
the requirement base-ref comparison and full site render; report skipped checks.

## Commits

Full imperative sentences in plain English — **not** Conventional Commits, no `docs:` prefix. Every
commit needs `Signed-off-by` (`git commit -s`); the DCO workflow fails the pull request otherwise.
