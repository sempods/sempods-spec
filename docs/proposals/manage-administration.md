# Make `manage` the administration of a context subtree

Status: Proposed; non-normative.
Owning issue: [#156](https://github.com/sempods/sempods-spec/issues/156)
Adoption: none yet. The sub-issues of #156 will own the normative changes.

## Purpose and scope

Today a `#manage` grant does three things at once. It reads and writes the context
([`SPS-GRANT-009`](../../spec/core/grants.md#SPS-GRANT-009)), it reaches every sub-context
([`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007)), and it creates and deletes contexts
([`SPS-CTX-019`](../../spec/modules/context-management.md#SPS-CTX-019)). Administration and data
access cannot be given apart.

That has costs:

- An owner console that manages a pod for its owner needs no data, but `#manage` would give it all of
  it. Implementations work around this with privileged scopes outside the grant model.
- A service's `#manage` root must be kept below the context namespace
  ([`SPS-AUTH-014`](../../spec/core/auth.md#SPS-AUTH-014)), because at the root it would read
  everything.
- The catalogue reports a `#manage` holder in all three relationships
  ([`SPS-CTX-034`](../../spec/core/contexts.md#SPS-CTX-034)), so `manageableContext` says nothing a
  client could not infer.

This proposal separates them. `manage` becomes the administration of a context subtree, with no data
access of its own. So that data access to a subtree stays possible, `read` and `write` reach a
context's descendants by the same slash rule `manage` uses today. It covers the grant model, the catalogue and the context-management module. It
does not specify an interface for grant administration: under
[#137](https://github.com/sempods/sempods-spec/issues/137) that stays with implementations, which a
client detects.

[The vision](../vision.md#what-belongs-in-the-contract) supports the split. What a grant means is
core contract; how an owner administers grants is not.

## Proposed contract and cases

### What each permission allows

| Grant on `R` | Reads `R` and below | Writes `R` and below | Administers `R` and below |
|---|---|---|---|
| `R#read` | yes | no | no |
| `R#write` | yes | yes | no |
| `R#manage` | no | no | yes |
| `R#write` and `R#manage` | yes | yes | yes |

All three permissions reach `R` and every context whose IRI begins with `R` followed by `/`, as
[`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007) states for `manage` today. `family#write`
therefore writes `family/kids` too. It does not reach `family-archive`.

`write` still implies `read`. `manage` implies neither. Somebody who should administer a subtree and
use its data holds both grants.

Today `read` and `write` reach only the context they name, and a subtree's data is reachable only
through `manage`. Without the extension, separating `manage` from data would leave no way to reach a
subtree's data at all. A household member who creates `family/trip` could not read it.

**Administration** of `R` covers:

- listing the grants anchored at `R` or below, and who holds them;
- adding and withdrawing those grants;
- creating and deleting contexts at or below `R`, where the context-management module is offered.

A grant anchored above `R` reaches `R` too, but a holder of `R#manage` cannot change it. It is
withdrawn where it is anchored. The pod owner holds `read`, `write` and `manage` on everything,
implicitly, as today ([`SPS-GRANT-011`](../../spec/core/grants.md#SPS-GRANT-011)).

Deleting a context deletes what the current contract deletes
([`SPS-CTX-017`](../../spec/modules/context-management.md#SPS-CTX-017)). A holder of `manage` alone
can therefore delete data it cannot read. That is administration, as a file-system administrator
removes a folder without reading it.

### The root anchor

`{pod}/_system/contexts#manage` administers every context of the pod. Every context IRI has the form
`{pod}/_system/contexts/…`, so [`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007) applies as
written. `read` and `write` at the anchor, or above it, stay invalid for everyone. Because they now cascade,
either would be the data wildcard that [`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005)
refuses.

| Grant | Valid? |
|---|---|
| `{pod}/_system/contexts#manage` | yes: administers every context |
| `{pod}/_system/contexts#read` | no |
| `{pod}#manage`, `{pod}/_system#manage` | no: above the anchor |
| `{pod}/_system/contexts/family#manage` | yes: administers `family` and below |

### Who holds `manage`

`manage` is held by people and by applications acting for a person. A service acting as itself holds
only `read` and `write`. A delegation of `manage` is bounded by what the person holds, like any other
delegation ([`SPS-GRANT-013`](../../spec/core/grants.md#SPS-GRANT-013)). It ends when the person loses
it, including when the pod changes owner.

An owner console is therefore an application the owner delegates `{pod}/_system/contexts#manage` to.
A household member who holds `family#manage` can delegate a console that administers `family` and
nothing else.

| Holder | Can hold `manage`? | Ends when |
|---|---|---|
| The owner | implicitly | ownership ends |
| A person | yes, explicitly | the grant is withdrawn |
| An application acting for a person | yes, within the person's grants | the person's grant or the delegation ends |
| A service acting as itself | no | — |

A service's own contexts are created for it by a person, for example when the person consents to the
service. A service no longer creates sub-contexts itself.

### Fresh confirmation for changes

An application can hold `manage` for a long time, so it may need the person present before it
changes who has access. The contract defines one signal for that and leaves the rest to the
implementation.

Where an implementation requires a fresh confirmation for an operation on a contract route, it
answers `401` with `WWW-Authenticate: Bearer error="insufficient_user_authentication"`, as
[RFC 9470](https://www.rfc-editor.org/rfc/rfc9470) defines. The client then sends the person through
a new authorization and retries with the token it receives.

Which operations need that is the implementation's choice. One reasonable split, which an
implementation may let the person adjust when they delegate:

| Class | Operations | Typical default |
|---|---|---|
| View | list contexts and grants | always allowed |
| Withdraw | withdraw a grant other than `manage` | allowed |
| Change | add a grant, withdraw a `manage` grant, create or delete a context, make one public | fresh confirmation |

Adding a grant shares data, even when the grant goes to somebody the administrator controls. The
change class exists so that a stolen long-lived token cannot share.

### The catalogue

`manageableContext` reports that the caller holds `manage` on the context. It no longer implies
`readableContext` or `writableContext`, and it does not depend on the context-management module.
Whether a pod offers creation and deletion stays a matter of module discovery.

| Caller holds on `notes` | `readableContext` | `writableContext` | `manageableContext` |
|---|---|---|---|
| `notes#read` | yes | no | no |
| `notes#write` | yes | yes | no |
| `notes#manage` | no | no | yes |
| root anchor `#manage` | no | no | yes, for every context |
| owner | yes | yes | yes |

A caller who holds only `manage` sees each context it administers in the catalogue, and its
description. It sees none of the data.

### Cases

| Request | Outcome |
|---|---|
| A delegated console with root `#manage` lists the catalogue | every context, as `manageableContext` only |
| The same console reads a resource in `notes` | refused, as for any context it cannot read |
| The same console creates `notes/2027` without a fresh confirmation, where the implementation requires one | `401` with `insufficient_user_authentication` |
| A holder of `family#manage` withdraws a grant anchored at `family/kids` | allowed |
| A holder of `family/kids#manage` withdraws a grant anchored at `family` | refused |
| A person holding `family#write` reads `family/trip`, created after the grant | allowed |
| An application holding `notes#read` reads `notes/work` | allowed: `read` reaches descendants |
| A service asks for `apps/sync#manage` | refused: services hold `read` and `write` only |
| A person loses `family#manage` | the console they delegated it to loses it on its next request |

## Rationale and compatibility

**Why one grant rather than privileged scopes.** A grant is durable server-side policy, resolved per
request and withdrawn on the next one ([`SPS-GRANT-001`](../../spec/core/grants.md#SPS-GRANT-001)–
[`003`](../../spec/core/grants.md#SPS-GRANT-003)). It is anchored at a context, so it can be limited to
a subtree, and it appears where grants are listed. A privileged scope has none of these properties
unless an implementation adds them. With `manage` as administration, the owner's implicit authority,
grants and delegations are the whole model.

**Why services hold no `manage`.** A service has no person behind it to confirm a change, and its
grants survive a change of owner. Administration of a person's data belongs to the person and the
applications they delegate to.

**Why `read` and `write` cascade.** Grants follow the context tree people see. A space with sub-spaces
is shared as a whole, as a folder is. One rule for all three permissions is also simpler to implement
and to explain than a rule for `manage` alone.

**What breaks.** The project is 0.x, and this changes observable behaviour:

- A holder of `#manage` alone loses read and write. Implementations migrate stored `#manage` grants:
  a person's to `#write` plus `#manage`, an application's and a service's to `#write`. Because `write`
  now cascades, each keeps the data access it had in the subtree.
- An existing `R#read` or `R#write` widens to `R`'s existing descendants. That conflicts with
  [`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019) for applications, which receive more only
  through a fresh consent. It is accepted as a one-time break: descendants exist today mostly under
  `manage` roots, which already cascaded. A migration lists the grants that widen, so an owner can
  review them. Somebody who wants an application to reach `notes` but not a private part of it keeps
  that part beside `notes` rather than under it.
- A service loses its `#manage` sandbox root and can no longer create sub-contexts. Its `#write` keeps
  reaching the sub-contexts it has.
- A client that infers write access from `manageableContext` must read `writableContext`.
- Privileged scopes that implementations defined for owner consoles become unnecessary.

**Affected requirements.**

| Requirement | Change |
|---|---|
| [`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005) | allow `manage` at the root anchor; `read` and `write` stay refused there |
| grants.md §2 grammar | `read` and `write` reach the context and its descendants |
| [`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007), [`-008`](../../spec/core/grants.md#SPS-GRANT-008) | the slash rule and the expansion apply to all three permissions |
| [`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019) | a note on the one-time widening at migration |
| [`SPS-GRANT-009`](../../spec/core/grants.md#SPS-GRANT-009) | `manage` implies neither `write` nor `read` |
| [`SPS-GRANT-011`](../../spec/core/grants.md#SPS-GRANT-011) | the owner holds the root anchor's `manage` plus `read` and `write` |
| [`SPS-GRANT-015`](../../spec/core/grants.md#SPS-GRANT-015), [`-016`](../../spec/core/grants.md#SPS-GRANT-016), [`-028`](../../spec/core/grants.md#SPS-GRANT-028), [`-033`](../../spec/core/grants.md#SPS-GRANT-033) | examples and rationale that derive `write` from `manage` |
| [`SPS-AUTH-013`](../../spec/core/auth.md#SPS-AUTH-013), [`SPS-AUTH-014`](../../spec/core/auth.md#SPS-AUTH-014) | a service holds `read` and `write` only; the root rule moves to `SPS-GRANT-005` |
| [`SPS-CTX-019`](../../spec/modules/context-management.md#SPS-CTX-019) | creation and deletion need `manage`; the fresh-confirmation signal applies |
| [`SPS-CTX-021`](../../spec/core/contexts.md#SPS-CTX-021), [`-034`](../../spec/core/contexts.md#SPS-CTX-034) | `manageableContext` alone for a `manage` holder |
| [`SPS-CORE-018`](../../spec/core/index.md#SPS-CORE-018) | a write with `manage` alone is refused like any write without `write` |
| [`SPS-MCP-011`](../../spec/modules/mcp.md#SPS-MCP-011), [`-027`](../../spec/modules/mcp.md#SPS-MCP-027), [`-030`](../../spec/modules/mcp.md#SPS-MCP-030) | an MCP client never needs `manage` |

The OpenAPI descriptions, `sps:manageableContext` in the vocabulary, the context-management module's
version and the requirement index change with them.

**Adoption order.** The cascade of `read` and `write` is part of this change of meaning and is
adopted with it. An implementation may deliver it in a later step than the separation of `manage`,
provided it does not claim conformance to the revision that contains it before then. Until it
delivers the cascade, it must not take from a migrated grant the descendants that `manage` reached:
otherwise a person loses data access in between.

**Other proposals.** [Access control](access-control.md) already separates read, data-write and
view-management authority; this applies that to grants. Its peer section changes: a manager changes
only what is anchored in its subtree, and withdrawing another `manage` is a change. Its
service-client section gains that services hold no `manage`. In
[context-contract.md](context-contract.md), the compatibility phase that keeps `manage ⇒ read/write`
ends, and the sentence that view management alone must not destroy source data goes. The
non-destructive lifecycle it recommends stays a separate question; either lifecycle is a change
under `manage`.

**Invariants.** The read and write sandboxes ([invariants 2 and 3](../../AGENTS.md#non-negotiable-invariants))
are unchanged: a request still reads and writes only where it holds `read` or `write`.

## Decisions requiring resolution

- How a client asks for `#write` and `#manage` together in one authorization, given
  [`SPS-GRANT-010`](../../spec/core/grants.md#SPS-GRANT-010).
- Whether a `manage`-only caller's view of descriptions
  ([`SPS-CTX-024`](../../spec/core/contexts.md#SPS-CTX-024)) needs an explicit statement.
- Which parameters accompany `insufficient_user_authentication` (`max_age`, `acr_values`), and how
  long a fresh confirmation lasts.
