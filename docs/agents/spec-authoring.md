# Procedure: write a normative statement

How a requirement is formed, identified, numbered and withdrawn. Read
[`documentation-strategy.md`](documentation-strategy.md) first — this applies its rules to the one
document type that only exists here, and does not restate them.

Required before writing or editing anything under `spec/`.

## 1. Decide whether it is a requirement at all

Evaluate the proposal against [the vision](../vision.md), the canonical source of
requirement-selection criteria. Record the rationale and intended core/module scope in the owning
issue; a substantial design may link a proposal. Check that the actor belongs to the chapter's
scope, that the obligation is testable, and that it states one thing an implementer can satisfy or
violate. Split independent obligations so a conformance report can identify which failed.

A change to a chapter applies the same test to the requirements it touches. Many were taken over
from the reference implementation without it. Remove one the test no longer supports, or one another
requirement already covers, as [§5](#5-withdraw-never-delete) allows.

### Standards incorporation

Apply [`SPS-CORE-021`](../../spec/core/index.md#SPS-CORE-021): the chapter's SPS requirements select
the actors, operations and capabilities, including conditional ones; standards supply their behavior. Evaluate that
selection against [the vision](../vision.md), including obligations inherited through a reference.
A library's full feature set is not a reason to require it of every implementation.

When adding or revising a binding profile, identify and link the standard and its version or dated
revision (an RFC number is sufficient). State the applicable scope and sections, and identify
sempods constraints or deviations with SPS IDs. Inherited obligations need no duplicate SPS IDs.
Mark references used only for explanation as informative.

When clarifying an existing declaration, check it against the chapter's SPS requirements and
preserve inherited behavior within their scope. Adding a capability or changing a deviation needs
an explicit normative change under [governance](../../GOVERNANCE.md). Record unresolved revision or
scope choices in the owning issue; an authoring cleanup does not settle them by importing the
latest or the whole standard.

## 2. Write it

RFC 2119 as clarified by RFC 8174: **only the uppercase forms are normative.** `MUST`, `MUST NOT`,
`REQUIRED`, `SHALL`, `SHALL NOT`, `SHOULD`, `SHOULD NOT`, `RECOMMENDED`, `MAY`, `OPTIONAL`. A
lowercase "must" in this repository is ordinary English and binds nobody, which is exactly why the
distinction is worth keeping.

Choosing the level:

- **`MUST`** — an implementation that does otherwise is not a sempods implementation. Reserve it for
  interoperability and for security. Every one of the non-negotiable invariants in the root
  `AGENTS.md` is a `MUST`.
- **`SHOULD`** — there is a real reason an implementation might deviate, and the chapter says what
  it is. A `SHOULD` with no conceivable exception is a `MUST` that somebody was nervous about.
- **`MAY`** — genuinely free. Note that a `MAY` still needs a requirement ID whenever a client is
  entitled to *rely on either outcome*, because that is a testable statement about the client's
  obligations.

A section of a chapter has three layers. It opens with what the reader can do there, with an
example. Then come the requirements, one obligation each. It ends with a table of cases where a
reader would otherwise have to work them out. The requirements bind. A standards profile that a
chapter declares binds as well, within the scope its requirements select
([`SPS-CORE-021`](../../spec/core/index.md#SPS-CORE-021)). Examples and cases are informative. They
must agree with the requirements, and each case cites the requirement it shows.

Subject and voice: name the actor. "The server MUST reject…", "A client MUST NOT assume…". A
requirement in the passive voice hides who is bound by it, and in a protocol with two sides that is
the ambiguity that costs an interoperability bug.

For a wording-only edit, preserve the actor, obligation level, conditions, exceptions and observable
outcomes. For example, shortening "MUST reject writes without `?context=`" to "MUST reject writes"
broadens the obligation.
If an implementation could pass before and fail after, or the reverse, follow
[normative adoption](../../GOVERNANCE.md#how-a-change-is-made) and
[the identifier lifecycle](#5-withdraw-never-delete).

## 3. Give it an ID

```
SPS-<AREA>-<NNN>
```

`AREA` is one of the registered areas below. `NNN` is the next unused number in that area, zero
padded to three digits, allocated in order of first appearance. Numbers are **never reused**, so the
next number is one above the highest that has *ever* existed in the area, withdrawn ones included.

While the deletion window is open a number freed by a deletion is an exception to that and returns
to the pool — `GOVERNANCE.md` §"Deleting and renumbering, before `0.1`" says why, and owns what
closes it and when. So while it is open the highest that has ever existed is the highest still in
the chapters, and once it shuts the two part company for good.

Registered areas:

| Area | Chapter | Part of |
|---|---|---|
| `CORE` | conformance, addressing, discovery, the error model | core |
| `CTX` | contexts | core **and** module — `core/contexts.md` and `modules/context-management.md` |
| `GRANT` | grants | core |
| `AUTH` | authorization and client identity | core |
| `CRUD` | LOD and system CRUD | core |
| `SPARQL` | the query surface | core |
| `FIND` | retrieval | core |
| `OIDC` | the OIDC bridge | module |
| `MEDIA` | pod-owned binaries | module |
| `MCP` | the MCP surface | module |

Adding an area is a change to this table and to the chapter map in
[`../../spec/README.md`](../../spec/README.md), in the same commit.

**An area may span core and a module.** Whether a requirement is mandatory is decided by the chapter
it stands in, which is what `check-requirements.py` reads to fill the `part` field of the index; the
identifier says which area a requirement belongs to and nothing about which half. `CTX` is the first
area to span both, and the alternative was renaming stable identifiers to gain a naming convention.

What a split does owe: the `Part of` column stops being one value and names the chapters, the module
needs an entry in `MODULE_VERSIONS`, the second home is recorded in `EXTRA_PARTS` in
[`check-requirements.py`](../../.github/scripts/check-requirements.py), and every citation of a moved
requirement has to be re-pointed — the link carries the chapter path, so it breaks whether or not the
identifier changes.

`EXTRA_PARTS` is what keeps the spanning deliberate. Because `part` is read from the chapter, a
requirement filed in the wrong half changes silently from optional to mandatory or back, and the
check that an area is *known* would not notice. So each area declares **which** chapters it may
appear in — not merely how many — and anything outside that set is an error. `CTX` names
`context-management` there, and nothing else does.

### The written form

A requirement is one paragraph, opened by its ID in bold code, preceded by an explicit HTML anchor:

```markdown
<a id="SPS-CRUD-011"></a>
**`SPS-CRUD-011`** — A write request MUST name exactly one context, as a `?context=` query
parameter carrying the context's full IRI. A request that names none, or more than one, MUST be
rejected with `400`.
```

Two conventions, both load-bearing:

- **The anchor.** Heading anchors drift when heading text is edited; an explicit `id` does not, and
  it is what makes `lod-crud.md#SPS-CRUD-011` a permanent address.
- **The opening.** The ID is the first thing in the paragraph, in that exact shape. That is what
  makes the requirement index generable from the text rather than maintained beside it — and an
  index maintained beside the text is an index that is wrong.

## 4. Module requirements are conditional

A requirement in a module **chapter** binds only an implementation that **advertises** that module at
the conformance discovery endpoint. The chapter and not the area: `CTX` spans both halves, so
`SPS-CTX-001` is mandatory and `SPS-CTX-015` is not, and reading conditionality off the identifier
would make the first of those optional. Write it as an ordinary requirement; do not hedge every sentence
with "if the media module is implemented". The chapter says once, at the top, that everything in it
is conditional on advertising the module.

What is *not* conditional: an implementation that advertises a module MUST satisfy all of it. There
is no partial module, for the same reason there is no partial core — a client that has to probe
which half it got is a client with no contract.

## 5. Withdraw, never delete

A requirement that is no longer wanted is **withdrawn**. Its ID stays out of circulation forever,
because it is cited in conformance suites, in implementation notes and in other people's test
reports.

```markdown
<a id="SPS-CRUD-007"></a>
**`SPS-CRUD-007`** — *Withdrawn in 0.3. Superseded by [`SPS-CRUD-019`](#SPS-CRUD-019).*
A write request MUST carry `Content-Type: application/ld+json`.
```

The original text stays, so a reader of an older conformance report can still find out what was
being claimed. Withdrawn requirements are not deleted at a later version either — this is the same
promise the vocabulary makes for RDF terms, and for the same reason.

A requirement whose *wording* is clarified without changing what it demands keeps its ID. A
requirement whose meaning narrows or widens gets a new ID and the old one is withdrawn. When in
doubt: if an implementation that passed before could now fail, it is a new ID.

**One exception, and it expires:** while the deletion window is open a requirement may be deleted
outright instead of withdrawn, and one whose meaning changes may keep its identifier instead of
yielding to a successor — `GOVERNANCE.md` §"Deleting and renumbering, before `0.1`" says when it
shuts, and it can shut before the tag. Check there rather than assuming it is still open. Deletion is for a statement
that should never have been written, or one a later requirement has swallowed whole; not for one
that is merely in the way; a withdrawal notice for
text nobody was ever bound by preserves a promise nobody was given. Update this repository's index
and OpenAPI citations together; track the downstream index and citation changes under
[Implementation follow-up](../../GOVERNANCE.md#implementation-follow-up). The requirements checker
reports the deletion as a notice so it is reviewed rather than absorbed.

The two are not interchangeable. Where a requirement has a half that a single pod can satisfy and a
half it cannot, the half is what goes — the identifier stays and the text narrows. Deleting a
requirement to be rid of one of its clauses throws away the clause that was right.

## 6. Check

- The ID is new, and higher than every ID ever issued in its area.
- The anchor matches the ID exactly, character for character.
- The chapter declares which standards it profiles, and the requirement is not restating one of
  them.
- If the HTTP surface moved, the OpenAPI description moved with it in the same commit.
- The applicable work record has acceptance, checks and documentation evidence under
  [Issue planning](documentation-strategy.md#issue-planning).
- The applicable [repository checks](../guides/repository-checks.md) pass.

## Pitfalls

- **Do not write a requirement for the reference implementation's behaviour just because it is the
  behaviour.** Storage layout, framework, error message wording, collection names: not the
  contract.
- **Do not let a requirement carry its own justification.** "The server MUST reject `SERVICE`,
  because federated queries are an SSRF surface" mixes the obligation with the argument, and a
  reader cannot tell whether the reason is also binding. The obligation goes in the chapter, the
  argument in a guide or proposal.
- **Do not number by section.** `SPS-CRUD-3.2.1` breaks the first time a section moves, which is the
  failure the flat scheme exists to avoid.
- **Do not renumber to close a gap.** Gaps are free; renumbering is a silent break in every document
  that cites the old number. The window before the `0.1` tag permits it, which is not the same as
  its being worth doing: a gap costs nothing to keep and a renumbering has to be worth its diff.
