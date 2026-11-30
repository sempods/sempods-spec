# Make `manage` the administration of a context subtree

Status: Proposed; non-normative.
Owning issue: [#156](https://github.com/sempods/sempods-spec/issues/156)
Adoption: none yet. The sub-issues of #156 will own the normative changes.

## Purpose and scope

Today a `#manage` grant does three things at once. It reads and writes the context
([`SPS-GRANT-009`](../../spec/core/grants.md#SPS-GRANT-009)), it reaches every sub-context
([`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007)), and it creates and deletes contexts
([`SPS-CTX-019`](../../spec/modules/context-management.md#SPS-CTX-019)). Administration and data
access cannot be given apart, and `manage` is the only way to reach a subtree at all.

That has costs:

- An owner console that manages a pod for its owner needs no data, but `#manage` would give it all of
  it. Implementations work around this with privileged scopes outside the grant model.
- A service's `#manage` root must be kept below the context namespace
  ([`SPS-AUTH-014`](../../spec/core/auth.md#SPS-AUTH-014)), because at the root it would read
  everything.
- The catalogue cannot report administration without data access
  ([`SPS-CTX-034`](../../spec/core/contexts.md#SPS-CTX-034)), because no grant gives one without the
  other.
- Somebody who should read a space and its sub-spaces can only be given `manage`, with everything it
  brings.

This proposal separates them. `manage` becomes the administration of a context, with no data access
of its own. Each permission gets a second form, written with `**`, that reaches the context's
subtree; the plain form keeps reaching the one context it names. The proposal covers the grant
model, the catalogue and the context-management module. It does not specify an interface for grant
administration: under [#137](https://github.com/sempods/sempods-spec/issues/137) that stays with
implementations, which a client detects.

[The vision](../vision.md#what-belongs-in-the-contract) supports the split. What a grant means is
core contract; how an owner administers grants is not.

A portable conformance suite can test what `manage` means through its effects: catalogue
membership, the denial of data reads and writes, the end of a delegation, and context creation and
deletion where the module is offered. It cannot test through shared routes that a manager may list,
add or withdraw grants, because no shared route does that. Those operations need an
implementation-specific test adapter that performs them as the tested principal. Seeding grants as
fixtures tests their effects, not who may administer them.

## Proposed contract and cases

### What each permission allows

| Grant on `R` | Reads | Writes | Administers |
|---|---|---|---|
| `R#read` | `R` | — | — |
| `R#read**` | `R` and below | — | — |
| `R#write` | `R` | `R` | — |
| `R#write**` | `R` and below | `R` and below | — |
| `R#manage` | — | — | `R` |
| `R#manage**` | — | — | `R` and below |

"Below" means every context whose IRI begins with `R` followed by `/`, by the slash rule of
[`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007), including contexts created later.
`family#write**` writes `family/kids`; it does not reach `family-archive`. `**` is a fixed part of
the permission value, not a pattern, so the right side of a grant is one of six values
([`SPS-GRANT-006`](../../spec/core/grants.md#SPS-GRANT-006) changes accordingly).

`write` implies `read`, and `write**` implies `read**`. `manage` implies neither. Somebody who should
administer a space and use its data holds both, for example `family#write**` and `family#manage**`.

The plain forms keep today's meaning of `read` and `write`. Today's `manage` reaches the subtree, so
its reach is that of `manage**`.

**Administration** covers, within the manager's reach:

- listing the grants anchored there, and who holds them;
- adding and withdrawing those grants;
- deleting contexts there, and, with `manage**`, creating contexts below the anchor, where the
  context-management module is offered.

A manager adds only grants that reach no further than its own reach. A holder of `notes#manage` can
add `notes#read` but not `notes#read**`, and cannot create `notes/2027`. A grant anchored above the
manager's anchor reaches into its subtree too, but the manager cannot change it; it is withdrawn where
it is anchored. The pod owner holds every permission on everything, implicitly, as today
([`SPS-GRANT-011`](../../spec/core/grants.md#SPS-GRANT-011)).

Deleting a context deletes what the current contract deletes
([`SPS-CTX-017`](../../spec/modules/context-management.md#SPS-CTX-017)). A holder of `manage` alone
can therefore delete data it cannot read. Deleting a context is administration of the context, not a
write into it, as a file-system administrator removes a folder without writing to its files. This
needs a named exception to the write sandbox, below under §"Invariants".

### The root anchor

`{pod}/_system/contexts#manage**` administers every context of the pod. Every context IRI has the
form `{pod}/_system/contexts/…`, so the slash rule applies as written. The anchor takes only
`manage**`: the plain `manage` would administer the catalogue alone, which means nothing, and
`read**` or `write**` there would be the data wildcard that
[`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005) refuses.

| Grant | Valid? |
|---|---|
| `{pod}/_system/contexts#manage**` | yes: administers every context |
| `{pod}/_system/contexts#manage`, `#read`, `#read**`, `#write`, `#write**` | no |
| `{pod}#manage**`, `{pod}/_system#manage**` | no: above the anchor |
| `{pod}/_system/contexts/family#manage**` | yes: administers `family` and below |

The anchor is an exception for grant validation and delegation only. A grant otherwise names one
context ([`SPS-GRANT-001`](../../spec/core/grants.md#SPS-GRANT-001),
[`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005)), and `{pod}/_system/contexts` names the
catalogue, not a context ([`SPS-CTX-003`](../../spec/core/contexts.md#SPS-CTX-003),
[`SPS-CTX-004`](../../spec/core/contexts.md#SPS-CTX-004),
[`SPS-CTX-033`](../../spec/core/contexts.md#SPS-CTX-033)). The catalogue IRI never becomes a context:
it is never a member of an expansion, a count or the catalogue, never a data target and never a
lifecycle target, also while the registry is empty.

### Who holds `manage`

`manage` is held by people and by applications acting for a person. A service acting as itself holds
only `read` and `write`, in either form. A delegation of `manage` is bounded by what the person holds,
like any other delegation ([`SPS-GRANT-013`](../../spec/core/grants.md#SPS-GRANT-013)). It ends when
the person loses it.

An owner console is therefore an application the owner delegates `{pod}/_system/contexts#manage**`
to. A household member who holds `family#manage**` can delegate a console that administers `family`
and nothing else.

| Holder | Can hold `manage`? | Ends when |
|---|---|---|
| The owner | implicitly | ownership ends |
| A person | yes, explicitly | the grant is withdrawn |
| An application acting for a person | yes, within the person's grants | the person's grant or the delegation ends |
| A service acting as itself | no | — |

A delegation of `manage` names an anchor and a reach, not a list of contexts. It must lie within what
the person holds; the owner holds the root anchor. A request for more is narrowed to the person's,
as any delegation is. Because a `**` delegation follows the anchor, it covers contexts created later,
including the first context of an empty pod.

| The person holds | The application asks for | It receives |
|---|---|---|
| owner, empty pod | root anchor | root anchor; it may create the first context |
| `family#manage**` | `family#manage**` | `family` and below, including later children |
| `family#manage**` | `family/kids#manage**` | `family/kids` and below |
| `family#manage**` | root anchor | narrowed to `family#manage**` |
| `family#manage` | `family#manage**` | narrowed to `family#manage` |
| `family#manage**` | `family-archive#manage**` | nothing: a sibling with the same prefix |

When the pod changes owner, only the former owner's implicit authority ends:

| On its next request | Result |
|---|---|
| The former owner's console | loses what only the implicit authority gave; keeps what explicit grants the former owner still holds give |
| A console delegated by another person | unchanged: that person's grants remain |
| Grants a console added for others before the change | unchanged: they are the pod's policy, not the console's |
| The former owner's console, after the former owner regains authority | nothing comes back by itself; a new delegation needs a new consent ([`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019)) |

A service's own contexts are created for it by a person, for example when the person consents to the
service. A service no longer creates sub-contexts itself.

### Changes and fresh confirmation

`manage` holds no data, but a manager can share it: it can add a grant for any identity, including
one it controls. An application that holds `manage` for a long time therefore holds that power for a
long time, and a stolen token carries it. Two rules bound it.

**Standing changes are a stated power.** Where the person lets an application make changes without
confirming them, the application can give data access within its reach, also to an identity it
controls. The protection is that every grant is visible where grants are listed, can be withdrawn,
and holds only within the manager's reach.

**A confirmation approves one change.** Where an implementation requires the person's confirmation,
the person approves the particular change: who receives which permission, in which reach, on which
context. A fresh sign-in alone does not do that. The token the client receives covers that change
and no other. How the change is shown and bound is the implementation's choice; RFC 9396
authorization details are one way.

An implementation that requires a confirmation for an operation on a contract route answers `401`
with the RFC 9470 error, alongside the resource metadata every Bearer challenge carries
([`SPS-AUTH-064`](../../spec/core/auth.md#SPS-AUTH-064)):

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="insufficient_user_authentication",
  resource_metadata="https://pods.example/alice/.well-known/oauth-protected-resource"
```

The client sends the person through a new authorization for that change and retries with the token
it receives. This `401` is distinct from the two answers a client already knows. An invalid or
expired token answers `401` with `invalid_token`. A caller without `manage` on the target answers
`403`, as today, and no confirmation would change that.

Which operations need a confirmation is the implementation's choice. One reasonable split, which an
implementation may let the person adjust when they delegate:

| Class | Operations | Typical default |
|---|---|---|
| View | list contexts and grants | always allowed |
| Withdraw | withdraw a grant other than `manage` | allowed |
| Change | add a grant, withdraw a `manage` grant, create or delete a context | confirmation |

Creating a private context gives nobody a grant. Creating it public makes the data written to it later
readable by anyone, so public creation is a change with that effect
([`SPS-CTX-015`](../../spec/modules/context-management.md#SPS-CTX-015)). The module does not change
`public` on an existing context; an implementation's own interface that does so treats it as a change.

### The catalogue

`manageableContext` reports that the caller administers the context. It no longer implies
`readableContext` or `writableContext`, and it does not depend on the context-management module.
Whether a pod offers creation and deletion stays a matter of module discovery.

| Caller holds | on `notes` | on `notes/work` |
|---|---|---|
| `notes#read` | readable | — |
| `notes#read**` | readable | readable |
| `notes#write**` | readable, writable | readable, writable |
| `notes#manage` | manageable | — |
| `notes#manage**` | manageable | manageable |
| root anchor | manageable | manageable |
| owner | readable, writable, manageable | readable, writable, manageable |

For the contexts it administers, `manage` authorizes the registry, not the data. The caller sees
those contexts in the catalogue and reads their descriptions
([`SPS-CTX-024`](../../spec/core/contexts.md#SPS-CTX-024),
[`SPS-CTX-032`](../../spec/core/contexts.md#SPS-CTX-032)): label, description, `public` and creation
time, with the usual validators ([`SPS-CTX-035`](../../spec/core/contexts.md#SPS-CTX-035)). It reads
none of the statements. Outside its reach nothing changes: a context it cannot see answers exactly as
an absent one, conditional requests included
([`SPS-CORE-017`](../../spec/core/index.md#SPS-CORE-017)).

### Flat implementations

An implementation may keep its contexts flat: it never registers a context below another registered
context. On such a pod nothing lies below a context, so each `**` form reaches what its plain form
reaches, and the implementation may store the two as one. It still accepts both forms, so that a
client needs no special case, and it still honours the root anchor, which reaches every context. It
refuses to create a context below a registered one.

### Cases

| Request | Outcome |
|---|---|
| A delegated console with the root anchor lists the catalogue | every context, as manageable only |
| The same console reads a resource whose statements are only in private `notes` | `404`, as for an absent resource |
| The same console queries `notes` with SPARQL or Find | success with empty results |
| The same console writes to `notes` | `403`, whether `notes` exists or not |
| The same console reads a resource in public `blog` | allowed, through public read alone |
| The same console creates `notes/2027`, where the implementation requires a confirmation | `401` with `insufficient_user_authentication` |
| A holder of `family#manage**` withdraws a grant anchored at `family/kids` | allowed |
| A holder of `family/kids#manage**` withdraws a grant anchored at `family` | refused |
| A holder of `notes#manage` adds `notes#read**` for Bob | refused: it reaches further than the manager |
| A person holding `family#write**` reads `family/trip`, created after the grant | allowed |
| An application holding `notes#read` reads `notes/work` | `404`: the plain form reaches `notes` only |
| An application holding `notes#read**` reads `notes/work` | allowed |
| A service asks for `apps/sync#manage**` | refused: services hold `read` and `write` only |
| A manager deletes `family/trip` | the context and its data are gone; grants naming it go and delegations are recomputed ([`SPS-GRANT-017`](../../spec/core/grants.md#SPS-GRANT-017)); `family/trip/day1` stays ([`SPS-CTX-018`](../../spec/modules/context-management.md#SPS-CTX-018)) |
| A manager re-creates `family/trip` | an empty context; nothing deleted returns |
| A person loses `family#manage**` | the console they delegated it to loses it on its next request |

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

**Why a second form rather than cascading every grant.** Spaces have sub-spaces, and sharing a space
with everything below it is common, so the subtree reach is needed once `manage` no longer gives it.
Making every grant reach its subtree would widen every existing `read` and `write` grant to the
descendants of its context, also for applications, which receive more only through a fresh consent
([`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019)). A second form keeps every existing grant
as it is, lets the person choose "only this space" or "with its sub-spaces" at consent, and can still
leave a private part out: `notes#read` reaches `notes` and not `notes/private`.

**What breaks.** The project is 0.x, and this changes observable behaviour:

- A holder of `#manage` alone loses read and write. Implementations migrate stored `R#manage` grants
  to `R#write**` for people, applications and services alike, which keeps exactly the data access
  `manage` gave. They keep no `manage`: administration now includes sharing, which none of them
  held. A migration lists the people it converted, so the owner can give `manage**` again where it
  is wanted.
- An application converted that way can no longer create or delete contexts. It asks for
  `manage**` in a new consent.
- A service loses its `#manage` sandbox root and can no longer create sub-contexts. Its `#write**`
  keeps reaching the sub-contexts it has.
- No existing `read` or `write` grant changes its reach.
- A client that infers write access from `manageableContext` must read `writableContext`.
- Privileged scopes that implementations defined for owner consoles become unnecessary.

**Affected requirements.**

| Requirement | Change |
|---|---|
| grants.md §2 grammar, [`SPS-GRANT-006`](../../spec/core/grants.md#SPS-GRANT-006) | six permission values; `**` is part of a value, not a wildcard |
| [`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005), [`SPS-GRANT-001`](../../spec/core/grants.md#SPS-GRANT-001), [`SPS-CTX-003`](../../spec/core/contexts.md#SPS-CTX-003), [`-004`](../../spec/core/contexts.md#SPS-CTX-004) | the root anchor, with `manage**` only, as the one grant that names no context |
| [`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007), [`-008`](../../spec/core/grants.md#SPS-GRANT-008) | the slash rule and the expansion apply to the `**` forms |
| [`SPS-GRANT-009`](../../spec/core/grants.md#SPS-GRANT-009) | `manage` implies neither `write` nor `read`; `write**` implies `read**` |
| [`SPS-GRANT-011`](../../spec/core/grants.md#SPS-GRANT-011) | the owner holds the root anchor plus every data permission |
| [`SPS-GRANT-015`](../../spec/core/grants.md#SPS-GRANT-015), [`-016`](../../spec/core/grants.md#SPS-GRANT-016), [`-028`](../../spec/core/grants.md#SPS-GRANT-028), [`-033`](../../spec/core/grants.md#SPS-GRANT-033) | examples and rationale that derive `write` from `manage` |
| [`SPS-AUTH-013`](../../spec/core/auth.md#SPS-AUTH-013), [`SPS-AUTH-014`](../../spec/core/auth.md#SPS-AUTH-014) | a service holds `read` and `write` only; the root rule moves to `SPS-GRANT-005` |
| [`SPS-AUTH-064`](../../spec/core/auth.md#SPS-AUTH-064) | the confirmation challenge carries the resource metadata |
| [`SPS-CTX-017`](../../spec/modules/context-management.md#SPS-CTX-017), [`SPS-CTX-019`](../../spec/modules/context-management.md#SPS-CTX-019) | creation needs `manage**` above the target, deletion `manage` reaching it; the confirmation signal applies; deletion as administration |
| [`SPS-CTX-021`](../../spec/core/contexts.md#SPS-CTX-021), [`-034`](../../spec/core/contexts.md#SPS-CTX-034) | `manageableContext` alone for a `manage` holder |
| [`SPS-CTX-024`](../../spec/core/contexts.md#SPS-CTX-024), [`SPS-CORE-017`](../../spec/core/index.md#SPS-CORE-017) | `manage` authorizes the registry within its reach; outside it, hidden equals absent |
| [`SPS-CORE-018`](../../spec/core/index.md#SPS-CORE-018) | a write with `manage` alone is refused like any write without `write` |
| [`SPS-MEDIA-009`](../../spec/modules/media.md#SPS-MEDIA-009), [`-021`](../../spec/modules/media.md#SPS-MEDIA-021), [`-022`](../../spec/modules/media.md#SPS-MEDIA-022) | the `**` forms as the source of subtree read access; media assignments on deletion |
| [`SPS-MCP-011`](../../spec/modules/mcp.md#SPS-MCP-011), [`-027`](../../spec/modules/mcp.md#SPS-MCP-027), [`-030`](../../spec/modules/mcp.md#SPS-MCP-030) | an MCP client never needs `manage` |

The OpenAPI descriptions, `sps:manageableContext` in the vocabulary, the context-management module's
version, the requirement index and the subtree rule in [`spec/README.md`](../../spec/README.md)
change with them. So do these informative documents:
[the registry guide](../guides/context-registry.md), which expects a manager in all three sets;
[data access](data-access.md), which ties `manageableContext` to the module;
[the ACP profile](authorization-implementation/acp-profile.md), which maps context management to
read and write; and [the resharing example](../../examples/70-resharing.md).

**Other proposals.** [Access control](access-control.md) already separates read, data-write and
view-management authority; this applies that to grants. Its peer section changes: a manager changes
only what lies within its reach, and withdrawing another `manage` is a change. Its service-client
section gains that services hold no `manage`. In [context-contract.md](context-contract.md), the
compatibility phase that keeps `manage ⇒ read/write` ends, and the sentence that view management
alone must not destroy source data goes. The non-destructive lifecycle it recommends stays a separate
question; either lifecycle is a change under `manage`.

**Invariants.** This proposal asks for one reassessment
([invariants](../../AGENTS.md#non-negotiable-invariants)). Invariant 3, the write sandbox, gains a
named exception: deleting a context through the lifecycle is administration of the context, not a
write into it. Every data write still needs `write` on its target. Invariant 2, the read sandbox, is
unchanged: a request reads only where it holds `read`, `write` or their `**` forms, or where public
read applies.

## Decisions requiring resolution

- How the person selects independent modes and their reach, such as `write**` and `manage**`, at
  consent, without a context-naming OAuth scope
  ([`SPS-AUTH-024`](../../spec/core/auth.md#SPS-AUTH-024)).
  [`SPS-GRANT-010`](../../spec/core/grants.md#SPS-GRANT-010) does not restrict that combination.
- How a client learns that a pod is flat before it offers sub-spaces, and which answer refuses a
  creation below a registered context. This includes how flat pods relate to the type roots
  `apps/{id}/…` ([`SPS-CTX-006`](../../spec/core/contexts.md#SPS-CTX-006),
  [`SPS-CTX-012`](../../spec/modules/context-management.md#SPS-CTX-012)).
- Which parameters accompany `insufficient_user_authentication` (`max_age`, `acr_values`), and how a
  confirmation names the change it approves.
