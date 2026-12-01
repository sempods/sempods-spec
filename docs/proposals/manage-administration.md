# Make `manage` the administration of a context subtree

Status: Adopted; non-normative.
Owning issue: [#156](https://github.com/sempods/sempods-spec/issues/156)
Adoption: the [grants chapter](../../spec/core/grants.md) now defines the five permissions, with
`manage` as administration. A manager may delete a context, and the registry shows a context's
description within the manager's reach. The grant string is notation only.
[#158](https://github.com/sempods/sempods-spec/issues/158) adopted this and re-tested the chapter
against [the vision](../vision.md). It deleted `SPS-GRANT-004`, `-010`, `-016`, `-021`, `-022`,
`-027` and `-029`, and narrowed `-008` and `-017`.
[#159](https://github.com/sempods/sempods-spec/issues/159) left to the pod whether a service may
hold `manage`, and deleted `SPS-AUTH-013`, `-014` and `-015`.
[#160](https://github.com/sempods/sempods-spec/issues/160) made `manageableContext` mean that
`manage` reaches a context, left a pod's internal policy model to the pod, and removed the delegation
types from context names. The catalogue reports no management anchors; it lists registered contexts
only. [#161](https://github.com/sempods/sempods-spec/issues/161) adopted the approval signal and
its guarantees (`SPS-AUTH-069` to `-071`) and the consent for `manage` (`SPS-AUTH-072`), and
deleted `SPS-AUTH-044`. It did not adopt the class table below.
[#162](https://github.com/sempods/sempods-spec/issues/162) made the MCP `authorize` tool
acknowledge only a bearer that can read or write, left `manage` out of the MCP instructions, and
deleted `SPS-MCP-008`. [#163](https://github.com/sempods/sempods-spec/issues/163) aligned the
proposals, guides and examples, and mapped `manage` to `acl:Control` in the ACP profile. With it,
every sub-issue of #156 is done; this text keeps the rationale and the owner-console cases.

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
  (`SPS-AUTH-014`, since deleted), because at the root it would read
  everything.
- The catalogue cannot report administration without data access
  ([`SPS-CTX-034`](../../spec/core/contexts.md#SPS-CTX-034)), because no grant gives one without the
  other.
- Somebody who should read a space and its sub-spaces can only be given `manage`, with everything it
  brings.

This proposal separates them. `manage` becomes the administration of a context, with no data access
of its own and the same subtree reach it has today. `read` and `write` get a second form, written
with `**`, that reaches the context's subtree; their plain form keeps reaching the one context it
names. The proposal covers the grant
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
| `R#manage` | — | — | `R` and below |

"Below" means every context whose IRI begins with `R` followed by `/`, by the slash rule of
[`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007), including contexts created later.
`family#write**` writes `family/kids`; it does not reach `family-archive`. `**` is a fixed part of
the permission value, not a pattern, so the right side of a grant is one of five values
([`SPS-GRANT-006`](../../spec/core/grants.md#SPS-GRANT-006) changes accordingly). `manage` has the
subtree reach only: a manager of `R` administers everything below it, so deleting `R` never removes
a grant the manager does not administer.

`write` implies `read`, and `write**` implies `read**`; a `**` form also implies its plain form.
`manage` implies neither. A request names no permission that another one it names already implies:
`read**` with `write**` and `read` with `write**` are redundant, while `read**` with `write` gives
something neither gives alone. How the person selects such combinations at consent belongs to
#161. Whatever the selection, [`SPS-GRANT-013`](../../spec/core/grants.md#SPS-GRANT-013) limits what the application
receives. Somebody who should administer a space and use its data holds both, for example
`family#write**` and `family#manage`.

The plain forms keep today's meaning of `read` and `write`, and `manage` keeps its subtree reach.

**Administration** covers, within the manager's reach:

- listing the grants anchored there, and who holds them;
- adding and withdrawing those grants;
- creating and deleting contexts at or below the anchor, where the context-management module is
  offered, as [`SPS-GRANT-033`](../../spec/core/grants.md#SPS-GRANT-033) authorizes a target
  whether or not it is registered. The root anchor itself is never a lifecycle target.

A manager adds and withdraws grants anchored at or below its anchor, in either reach. A grant
anchored above the manager's anchor is outside its reach, whatever its value: a `**` form or
`manage` there reaches into the subtree, a plain form does not, and either is withdrawn where it is
anchored. A manager anchored exactly at `R` that deletes `R` deletes its own grant with it and
cannot re-create `R`; a manager anchored above `R` can. The pod owner holds every permission on
everything, implicitly, as today
([`SPS-GRANT-011`](../../spec/core/grants.md#SPS-GRANT-011)).

Deleting a context deletes what the current contract deletes
([`SPS-CTX-017`](../../spec/modules/context-management.md#SPS-CTX-017)). A holder of `manage` alone
can therefore delete data it cannot read. Deleting a context is administration of the context, not a
write into it, as a file-system administrator removes a folder without writing to its files. This
needs a named exception to the write sandbox, below under §"Invariants".

### The root anchor

`{pod}/_system/contexts#manage` administers every context of the pod. Every context IRI has the
form `{pod}/_system/contexts/…`, so the slash rule applies as written. The anchor takes only
`manage`: `read**` or `write**` there would be the data wildcard that
[`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005) refuses, and the plain forms would name
the catalogue, which holds no data.

| Grant | Valid? |
|---|---|
| `{pod}/_system/contexts#manage` | yes: administers every context |
| `{pod}/_system/contexts#read`, `#read**`, `#write`, `#write**` | no |
| `{pod}#manage`, `{pod}/_system#manage` | no: above the anchor |
| `{pod}/_system/contexts/family#manage` | yes: administers `family` and below |

The anchor is an exception for grant validation and delegation only. A grant otherwise names one
context ([`SPS-GRANT-001`](../../spec/core/grants.md#SPS-GRANT-001),
[`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005)), and `{pod}/_system/contexts` names the
catalogue, not a context ([`SPS-CTX-004`](../../spec/core/contexts.md#SPS-CTX-004),
[`SPS-CTX-033`](../../spec/core/contexts.md#SPS-CTX-033)). The catalogue IRI never becomes a context:
it is never a member of an expansion, a count or the catalogue, never a data target and never a
lifecycle target, also while the registry is empty.

### Who holds `manage`

`manage` can be held by people, by applications acting for a person, and by services. Which of them
a pod allows is its own choice (#159). The reference implementation, for example, gives a service
`manage` only on an area of its own. A delegation of `manage` is bounded by what the person holds,
like any other delegation ([`SPS-GRANT-013`](../../spec/core/grants.md#SPS-GRANT-013)). It ends when
the person loses it.

An owner console is therefore an application the owner delegates `{pod}/_system/contexts#manage`
to. A household member who holds `family#manage` can delegate a console that administers `family`
and nothing else.

| Holder | Can hold `manage`? | Ends when |
|---|---|---|
| The owner | implicitly | ownership ends |
| A person | yes, explicitly | the grant is withdrawn |
| An application acting for a person | yes, within the person's grants | the person's grant or the delegation ends |
| A service acting as itself | where the pod allows it, typically on an area of its own | the grant is withdrawn |

Every delegation is intersected per permission and per reach. If the person holds `notes#write` and
`notes#read**`, and an application asks for `notes#write**`, the application receives `notes#write`
and `notes#read**`: it writes `notes` alone and reads the subtree, including children created later.
The intersection is kept as permissions and reaches, not as a list of today's children, so that
later children follow it ([`SPS-GRANT-028`](../../spec/core/grants.md#SPS-GRANT-028) and
[`SPS-GRANT-033`](../../spec/core/grants.md#SPS-GRANT-033) change accordingly).

A narrowing recomputes the same intersection
([`SPS-GRANT-015`](../../spec/core/grants.md#SPS-GRANT-015)). The application keeps what the person
still holds of what it was given: an application given `notes#write**`, whose person now holds
`notes#write` and `notes#read**`, keeps those two. If the person later holds `notes#write**` again,
the application does not regain it without a new consent
([`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019)).

A delegation of `manage` names an anchor, not a list of contexts. It must lie at or below an anchor
where the person holds `manage`; the owner holds the root anchor. A request for more is narrowed to
the person's, as any delegation is. Because the delegation follows the anchor, it covers contexts
created later, including the first context of an empty pod.

| The person holds | The application asks for | It receives |
|---|---|---|
| owner, empty pod | root anchor | root anchor; it may create the first context |
| `family#manage` | `family#manage` | `family` and below, including later children |
| `family#manage` | `family/kids#manage` | `family/kids` and below |
| `family#manage` | root anchor | narrowed to `family#manage` |
| `family#manage` | `family-archive#manage` | nothing: a sibling with the same prefix |

A delegation of the root anchor is not empty on an empty pod, so the flow issues the token, also
when the request includes `public-read`. An intersection is empty only where it gives neither data nor
administration; only then does [`SPS-GRANT-014`](../../spec/core/grants.md#SPS-GRANT-014) answer
`consent_required`. #161 deleted `SPS-AUTH-044`, which refused such a token.

When the pod changes owner, only the former owner's implicit authority ends:

| On its next request | Result |
|---|---|
| The former owner's console | loses what only the implicit authority gave; keeps what explicit grants the former owner still holds give |
| A console delegated by another person | unchanged: that person's grants remain |
| Grants a console added for others before the change | unchanged: they are the pod's policy, not the console's |
| The former owner's console, after the former owner regains authority | nothing comes back by itself; a new delegation needs a new consent ([`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019)) |

A service that holds `manage` on an area of its own creates its contexts there itself. Where a pod
gives a service no `manage`, the pod creates them for it, for example when a person approves the
service.

### Changes and fresh confirmation

`manage` holds no data, but a manager can share it: it can add a grant for any identity, including
one it controls. An application that holds `manage` for a long time therefore holds that power for a
long time, and a stolen token carries it. Two rules bound it.

**Standing changes are a stated power.** Where the person lets an application make changes without
confirming them, the application can give people data access within its reach, also to an identity
it controls, and it can give such an identity `manage` within its reach, which then grants on its
own. The protection is that every grant is visible where grants are listed, can be withdrawn, and
holds only within the manager's reach. Ending the application's delegation does not undo what it
did: the grants it added stay until they are withdrawn, and reads and deletions that happened are
not reversed. On a pod that asks for no confirmation, delegating `manage` is itself the permission
for standing changes, and the consent tells the person so, as it tells them what any other
permission allows.

A manager adds grants for people and for services, as far as the pod allows. It does not add to
or widen what an application holds for a person: that delegation changes only through the person's
own consent ([`SPS-GRANT-013`](../../spec/core/grants.md#SPS-GRANT-013),
[`SPS-GRANT-019`](../../spec/core/grants.md#SPS-GRANT-019)). It may withdraw a delegation within its
reach, which only narrows.

**A confirmation approves one change.** Where an implementation requires the person's confirmation,
the person approves the particular change, and a fresh sign-in alone does not do that. How the
change is shown and bound is the implementation's choice; RFC 9396 authorization details are one
way. Every binding has these properties:

- It names everything that decides the change's effect: the operation, the context and, for a
  grant, the permission value with its reach and the recipient. An application's delegation is
  named by the application together with the person it acts for
  ([`SPS-GRANT-002`](../../spec/core/grants.md#SPS-GRANT-002)). A creation is named with its whole
  request body.
- A deletion covers the registration the person saw, not a context registered later at the same
  IRI, even one whose description is identical.
- It is used once and is spent when the change takes effect. Any later request needs a new
  approval, a retry after a lost answer included; the client reads the current state before it
  asks again.
- The pod checks the manager's authority again when it executes the change: a manager who lost
  `manage` in between receives `403`, approval or not.

An implementation that requires a confirmation for an operation on a contract route answers `401`
with the RFC 9470 error, alongside the resource metadata every Bearer challenge carries
([`SPS-AUTH-064`](../../spec/core/auth.md#SPS-AUTH-064)):

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="insufficient_user_authentication",
  resource_metadata="https://pods.example/alice/.well-known/oauth-protected-resource"
```

The client sends the person through a new authorization for that change and retries with the token
it receives. This `401` is a new answer in the error model
([`SPS-CORE-014`](../../spec/core/index.md#SPS-CORE-014),
[`SPS-CORE-015`](../../spec/core/index.md#SPS-CORE-015)). The pod decides authorization first
([`SPS-CORE-018`](../../spec/core/index.md#SPS-CORE-018)). Only a caller that passes that check
receives it. It is distinct from the two answers a client already knows. An invalid or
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

`manageableContext` reports that the caller administers the context, and so everything below it. It
no longer implies `readableContext` or `writableContext`, and it does not depend on the
context-management module. A console that sees `notes` as manageable may create below it wherever the
module is offered; whether it is offered stays a matter of module discovery.

The catalogue lists contexts, not anchors. On an empty pod, a console holding the root anchor and a
caller without it see the same empty catalogue and the same module discovery. The console learns
that it may create the first context from what it was delegated, or from the answer to its `PUT`.

| Caller holds | on `notes` | on `notes/work` |
|---|---|---|
| `notes#read` | readable | — |
| `notes#read**` | readable | readable |
| `notes#write**` | readable, writable | readable, writable |
| `notes#manage` | manageable | manageable |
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

### Pods without nested contexts

A `**` form reaches the same data as its plain form while no registered context lies below its
anchor. On a pod where no context lies below another, that holds for every grant on a registered
context. It is a consequence of the slash rule, not an exception: an implementation still accepts
both forms and stores them as given, because a context created later can make them differ. A pod
that does not offer the context-management module only has the contexts it receives otherwise; if
none of them is nested, it needs nothing beyond the slash rule. A pod that offers the module offers
all of it, nested creation included.

### Cases

| Request | Outcome |
|---|---|
| A delegated console with the root anchor lists the catalogue | every context, as manageable only |
| The same console reads a resource whose statements are only in private `notes` | `404`, as for an absent resource |
| The same console queries `notes` with SPARQL or Find | success with empty results |
| The same console writes to `notes` | `403`, whether `notes` exists or not |
| A request without credentials reads a resource in public `blog` | allowed: public read needs no grant, and the console's grants change nothing here |
| The same console creates `notes/2027`, where the implementation requires a confirmation | `401` with `insufficient_user_authentication` |
| A holder of `family#manage` withdraws Bob's `family/kids#read**` | allowed |
| A holder of `family/kids#manage` withdraws a grant anchored at `family` | refused: anchored above it |
| A holder of `family#manage` deletes `family`, where Bob holds `family#write**` | allowed; Bob's grant goes with `family`, within the manager's own reach |
| A person holding `family#write**` reads `family/trip`, created after the grant | allowed |
| An application holding `notes#read` reads `notes/work` | `404`: the plain form reaches `notes` only |
| An application holding `notes#read**` reads `notes/work` | allowed |
| A service asks for `apps/sync#manage` | the pod decides; where it agrees, the service administers `apps/sync` and below |
| A manager deletes `family/trip` | the context and its data are gone; grants naming it go and delegations are recomputed ([`SPS-GRANT-017`](../../spec/core/grants.md#SPS-GRANT-017)); `family/trip/day1` stays ([`SPS-CTX-018`](../../spec/modules/context-management.md#SPS-CTX-018)) |
| A holder of `family#manage` re-creates `family/trip` | an empty context; nothing deleted returns |
| A holder of `family/trip#manage` deleted `family/trip` and tries to re-create it | `403`: its grant went with the context |
| A holder of `family#manage` sends `PUT` for the existing `family/kids` | `200` with the unchanged description ([`SPS-CTX-016`](../../spec/modules/context-management.md#SPS-CTX-016)) |
| A holder of `family/kids#manage` sends `PUT` for the existing `family/kids` | `200` with the unchanged description: its own anchor is within its reach |
| A person loses `family#manage` | the console they delegated it to loses it on its next request |

## Rationale and compatibility

**Why one grant rather than privileged scopes.** A grant is durable server-side policy, resolved per
request and withdrawn on the next one ([`SPS-GRANT-001`](../../spec/core/grants.md#SPS-GRANT-001)–
[`003`](../../spec/core/grants.md#SPS-GRANT-003)). It is anchored at a context, so it can be limited to
a subtree, and it appears where grants are listed. A privileged scope has none of these properties
unless an implementation adds them. With `manage` as administration, the owner's implicit authority,
grants and delegations are the whole model.

**Why a pod may keep `manage` from services.** A service has no person behind it to confirm a
change, and its grants survive a change of owner. A pod for one person may therefore give a service
`manage` only on an area of its own, or not at all. No client observes that choice, so the contract
leaves it to the pod (#159).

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
  held. A migration lists the people and services it converted, so the owner can give `manage` again
  where it is wanted.
- An application converted that way can no longer create or delete contexts. It asks for `manage`
  in a new consent.
- A service loses its `#manage` sandbox root and can no longer create sub-contexts, until the pod
  gives it `manage` on its area again. Its `#write**` keeps reaching the sub-contexts it has.
- No existing `read` or `write` grant changes its reach.
- A client that infers write access from `manageableContext` must read `writableContext`.
- Privileged scopes that implementations defined for owner consoles become unnecessary.

**Affected requirements.**

| Requirement | Change |
|---|---|
| grants.md §2 grammar, [`SPS-GRANT-006`](../../spec/core/grants.md#SPS-GRANT-006) | five permission values; `**` is part of a value, not a wildcard |
| [`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005), [`SPS-GRANT-001`](../../spec/core/grants.md#SPS-GRANT-001), [`SPS-CTX-004`](../../spec/core/contexts.md#SPS-CTX-004) | the root anchor, with `manage` only, as the one grant that names no context |
| [`SPS-GRANT-007`](../../spec/core/grants.md#SPS-GRANT-007), [`-008`](../../spec/core/grants.md#SPS-GRANT-008) | the slash rule and the expansion apply to the `**` forms |
| [`SPS-GRANT-009`](../../spec/core/grants.md#SPS-GRANT-009) | `manage` implies neither `write` nor `read`; `write**` implies `read**` |
| [`SPS-GRANT-011`](../../spec/core/grants.md#SPS-GRANT-011) | the owner holds the root anchor plus every data permission |
| [`SPS-GRANT-015`](../../spec/core/grants.md#SPS-GRANT-015) | recompute existing delegations when the person loses effective authority |
| [`SPS-GRANT-028`](../../spec/core/grants.md#SPS-GRANT-028), [`-033`](../../spec/core/grants.md#SPS-GRANT-033) | expansion and absent targets for the `**` forms, kept as reach rather than a list of contexts |
| `SPS-AUTH-013`, `-014`, `-015`, deleted by #159 | the pod decides whether a service may hold `manage`; the root rule is [`SPS-GRANT-005`](../../spec/core/grants.md#SPS-GRANT-005) |
| [`SPS-AUTH-064`](../../spec/core/auth.md#SPS-AUTH-064), [`SPS-CORE-014`](../../spec/core/index.md#SPS-CORE-014), [`-015`](../../spec/core/index.md#SPS-CORE-015) | the confirmation challenge: resource metadata, a new answer in the error model, after authorization |
| [`SPS-GRANT-013`](../../spec/core/grants.md#SPS-GRANT-013), [`-028`](../../spec/core/grants.md#SPS-GRANT-028) | intersect the request, the approval and the effective authority per permission and reach |
| [`SPS-GRANT-014`](../../spec/core/grants.md#SPS-GRANT-014), `SPS-AUTH-044` (deleted in #161) | an intersection that administers is not empty, also on a pod without contexts |
| [`SPS-CTX-017`](../../spec/modules/context-management.md#SPS-CTX-017), [`SPS-CTX-019`](../../spec/modules/context-management.md#SPS-CTX-019) | creation and deletion need `manage` reaching the target; the confirmation signal applies; deletion as administration |
| [`SPS-CTX-033`](../../spec/core/contexts.md#SPS-CTX-033), [`-034`](../../spec/core/contexts.md#SPS-CTX-034) | `manageableContext` alone for a `manage` holder |
| [`SPS-CTX-024`](../../spec/core/contexts.md#SPS-CTX-024), [`SPS-CORE-017`](../../spec/core/index.md#SPS-CORE-017) | `manage` authorizes the registry within its reach; outside it, hidden equals absent |
| [`SPS-CORE-018`](../../spec/core/index.md#SPS-CORE-018) | a write with `manage` alone is refused like any write without `write` |
| [`SPS-MEDIA-009`](../../spec/modules/media.md#SPS-MEDIA-009), [`-021`](../../spec/modules/media.md#SPS-MEDIA-021), [`-022`](../../spec/modules/media.md#SPS-MEDIA-022) | the `**` forms as the source of subtree read access; media assignments on deletion |
| [`SPS-MCP-011`](../../spec/modules/mcp.md#SPS-MCP-011), [`-027`](../../spec/modules/mcp.md#SPS-MCP-027), [`-030`](../../spec/modules/mcp.md#SPS-MCP-030) | an MCP client never needs `manage` |

The security stance's topology rule in [`AGENTS.md`](../../AGENTS.md#security-stance), the OpenAPI
descriptions, `sps:manageableContext` in the vocabulary, the context-management module's
version, the requirement index and the subtree rule in [`spec/README.md`](../../spec/README.md)
change with them. So do these informative documents:
[the registry guide](../guides/context-registry.md), which expects a manager in all three sets;
[data access](data-access.md), which ties `manageableContext` to the module;
[the ACP profile](authorization-implementation/acp-profile.md), which maps context management to
read and write and whose open choice on manage coverage now covers the `**` forms too;
[the authorization state](authorization-implementation/authorization-state.md), which closes modes
at ingestion and builds service sandboxes from `manage`; and
[the resharing example](../../examples/70-resharing.md).

**Other proposals.** [Access control](access-control.md) already separates read, data-write and
view-management authority; this applies that to grants. Its peer section changes: a manager changes
only what lies within its reach, and withdrawing another `manage` is a change. Its service-client
section gains that the pod decides whether a service may hold `manage`. In [context-contract.md](context-contract.md), the
compatibility phase that keeps `manage ⇒ read/write` ends, and the sentence that view management
alone must not destroy source data goes. The non-destructive lifecycle it recommends stays a separate
question; either lifecycle is a change under `manage`.

**Invariants.** This proposal asks for one reassessment
([invariants](../../AGENTS.md#non-negotiable-invariants)). Invariant 3, the write sandbox, gains a
named exception: deleting a context through the lifecycle is administration of the context, not a
write into it. Every data write still needs `write` on its target. Invariant 2, the read sandbox, is
unchanged: a request reads only where it holds `read`, `write` or their `**` forms, or where public
read applies. It keeps protecting every statement, including ordinary statements about a context's
IRI. The security stance's topology rule gains a matching qualification: within a manager's reach,
the registry shows that a private context exists and what its description says; everywhere else a
hidden context still answers as an absent one.

## Decisions requiring resolution

None remain. #161 settled both earlier questions: the person selects each context and its
permission at consent ([`SPS-AUTH-024`](../../spec/core/auth.md#SPS-AUTH-024)), and the signal
needs no parameters ([`SPS-AUTH-069`](../../spec/core/auth.md#SPS-AUTH-069)). A request format for
applications, such as RFC 9396 authorization details, can follow as an optional profile.
