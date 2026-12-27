# Make `manage` the administration of a context subtree

Status: Adopted; non-normative.
Owning issue: [#156](https://github.com/sempods/sempods-spec/issues/156)
Adoption: [#158](https://github.com/sempods/sempods-spec/issues/158) through
[#166](https://github.com/sempods/sempods-spec/pull/166),
[#159](https://github.com/sempods/sempods-spec/issues/159) through
[#169](https://github.com/sempods/sempods-spec/pull/169),
[#160](https://github.com/sempods/sempods-spec/issues/160) through
[#170](https://github.com/sempods/sempods-spec/pull/170),
[#161](https://github.com/sempods/sempods-spec/issues/161) through
[#171](https://github.com/sempods/sempods-spec/pull/171),
[#162](https://github.com/sempods/sempods-spec/issues/162) through
[#172](https://github.com/sempods/sempods-spec/pull/172) and
[#163](https://github.com/sempods/sempods-spec/issues/163) through
[#173](https://github.com/sempods/sempods-spec/pull/173). The requirement changes of each, with the
deleted identifiers, are listed in
[#68](https://github.com/sempods/sempods-spec/issues/68#issuecomment-7315857824).

[#184](https://github.com/sempods/sempods-spec/issues/184) later renamed `manage` to `manage**`, made
`write` independent of `read` and allowed `read**` at the context namespace. The reasons are in
[Grant requests](grant-requests.md#five-permissions). This record uses the names of its time.

This record keeps the decision and the reasons the specification does not state. The behaviour
itself is in the chapters it points to.

## The problem

Before #156, a `manage` grant did three things at once. It read and wrote the context, it reached
every sub-context, and it created and deleted contexts. Administration and data access could not be
given apart, and `manage` was the only way to reach a subtree.

- An owner console that needs no data received all of it.
- A service's `manage` had to stay below the context namespace, because at the root it would read
  everything.
- The catalogue could not report administration without data access.
- Somebody who should read a space and its sub-spaces could only be given `manage`.

## The decision

`manage` administers a context and everything below it: the grants anchored there, and creating and
deleting contexts. It gives no data access. `read` and `write` have a second form, written with
`**`, that reaches the subtree. The plain form still reaches one context.

| Topic | Where it is specified |
|---|---|
| The five permissions, pod-wide `manage` and reach | [grants.md §2](../../spec/core/grants.md#2-permissions) and [§3](../../spec/core/grants.md#3-reach) |
| What `manage` allows, and which grants a manager administers | [grants.md §4](../../spec/core/grants.md#4-what-a-permission-allows) |
| Delegation per permission and reach | [grants.md §5](../../spec/core/grants.md#5-who-holds-what) |
| Deleting a context as administration | [`SPS-CTX-019`](../../spec/modules/context-management.md#SPS-CTX-019) and invariant 3 in [`AGENTS.md`](../../AGENTS.md#non-negotiable-invariants) |
| `manageableContext` | [`SPS-CTX-034`](../../spec/core/contexts.md#SPS-CTX-034) |
| Services | [auth.md, service clients](../../spec/core/auth.md#service-clients) |
| Approving a change, consent for `manage` | [auth.md §5](../../spec/core/auth.md#5-consent) |
| MCP | [`SPS-MCP-011`](../../spec/modules/mcp.md#SPS-MCP-011) |
| ACP mapping | [the ACP profile](authorization-implementation/acp-profile.md#proposed-mode-mapping) |

## Why it has this shape

**One grant, not privileged scopes.** A grant lives on the server and is checked on every request,
so withdrawing it takes effect on the next one. It is anchored at a context, so it can be limited to
a subtree, and it shows where grants are listed. A privileged scope has none of this unless an
implementation adds it. With `manage` as administration, the owner's implicit authority, grants and
delegations are the whole model.

**A second form, not every grant cascading.** If every grant reached its subtree, every existing
`read` and `write` grant would have widened, also for applications, which receive more only through
a new consent. The `**` form keeps every existing grant as it was. The person chooses "only this
space" or "with its sub-spaces", and can still leave a private part out: `notes#read` reaches
`notes` and not `notes/private`.

**Pods without nested contexts.** There a `**` form reaches the same data as its plain form. The pod
still stores both as given, because a context created later can make them differ.

**Who holds `manage` is the pod's choice.** No client can observe whether another identity holds
`manage`. A portable test suite cannot check that a service never receives it, because registration
and grant assignment belong to the implementation. So the contract says what `manage` allows
wherever it is held (decision of 2026-12-01 in #156). A pod for one person may give a service
`manage` only on an area of its own, for example `area#write**` with `area#manage`. A narrower
"lifecycle only" permission was not added. It would open a new concept.

**The catalogue lists contexts, not anchors.** On an empty pod, a console with pod-wide `manage` and
a caller without it see the same empty catalogue. The console learns that it may create the first
context from what it was delegated, or from the answer to its `PUT`.

**The approval stays bound inside the pod.** RFC 9470 tells a client that the sign-in does not meet
the resource's requirements. It does not bind an approval to one change. So the client side stays
plain RFC 9470, and the pod remembers which change the person approved. A binding that the client
drives would need RFC 9396 with a sempods type, which can come as an optional profile. Which
operations need an approval is the pod's choice. The proposal's table of operation classes was not
adopted.

**Standing changes are a stated power.** Where a pod asks for no approval, an application holding
`manage` can share data within its reach, also with an identity it controls. A grant it added stays
after its delegation ends. The protection is that every grant is listed, can be withdrawn and holds
only within the manager's reach, and that the consent says so.

**What a portable suite can test.** It tests `manage` through its effects: catalogue membership,
refused data reads and writes, the end of a delegation, and creating and deleting contexts where the
module is offered. Listing, adding and withdrawing grants has no shared route
([#137](https://github.com/sempods/sempods-spec/issues/137)). Testing who may do that needs an
implementation-specific adapter.

## Migration

The project is 0.x, and this changed observable behaviour. An implementation migrates each stored
`R#manage` grant to `R#write**`, which keeps exactly the data access `manage` gave. It lists whom it
converted, so the owner can give `manage` again where it is wanted. An application converted that
way asks for `manage` in a new consent. No existing `read` or `write` grant changes its reach. A
client that inferred write access from `manageableContext` reads `writableContext` instead. The
reference implementation tracks this in sempods/sempods-kotlin#513, sempods/sempods-kotlin#514 and
sempods/sempods-kotlin#515.
