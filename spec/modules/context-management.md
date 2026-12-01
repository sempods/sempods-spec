# Module: Context management

**Optional.** Everything in this chapter binds only an implementation that advertises the module IRI
`https://schema.sempods.org/module/context-management` at the conformance endpoint
([`SPS-CORE-005`](../core/index.md#SPS-CORE-005)). Contexts themselves are core
([`../core/contexts.md`](../core/contexts.md)); what is optional is a client-facing surface for
**creating and deleting** them.

What a context IRI may be is core ([`../core/contexts.md`](../core/contexts.md) §2), because it
holds however a context comes into existence. This chapter enforces those rules when it creates one.
A pod without the module provisions its contexts in its own way. A pod with the module can start
with no context and let its owner create the first one.

The requirements here carry `SPS-CTX-` identifiers, which is the same area the core contexts
chapter uses. That is deliberate: `SPS-CORE-003` makes an identifier permanent from the `0.1` tag,
so a requirement that becomes conditional keeps the name it already had. **What decides whether a
requirement is mandatory is the chapter it stands in**, which is what `requirements.json` reports in
its `part` field — never the identifier.

**Status: this text decides, and can still change.** See [`../../GOVERNANCE.md`](../../GOVERNANCE.md).

Profiles: RFC 9110. Error codes are [`../core/index.md`](../core/index.md) §5; authorization is
[`../core/grants.md`](../core/grants.md).

## 1. The route and the name

<a id="SPS-CTX-005"></a>
**`SPS-CTX-005`** — The management route and the context IRI MUST be the same string:
`PUT {pod}/_system/contexts/family/trip` manages exactly the context
`{pod}/_system/contexts/family/trip`.

Internally, a pod can use its own identifiers. The client interface uses full IRIs under
[`SPS-CTX-002`](../core/contexts.md#SPS-CTX-002).

## 2. What a context may be called

A caller whose `manage` reaches `projects` can create `projects/alpha`. It cannot create
`projects/_system/alpha`, because the segment `_system` is reserved.

<a id="SPS-CTX-009"></a>
**`SPS-CTX-009`** — An implementation MUST accept a freely chosen context name that breaks neither
[`SPS-CTX-010`](../core/contexts.md#SPS-CTX-010) nor
[`SPS-CTX-013`](../core/contexts.md#SPS-CTX-013).

| Path | Accepted | Rule |
|---|---|---|
| `privat`, `2026-sommer`, `projects/alpha`, `apps/sync` | yes | `SPS-CTX-009` |
| `projects/_system/alpha` | no | [`SPS-CTX-010`](../core/contexts.md#SPS-CTX-010) |
| `projects//alpha`, with an empty segment | no | [`SPS-CTX-013`](../core/contexts.md#SPS-CTX-013) |

<a id="SPS-CTX-014"></a>
**`SPS-CTX-014`** — This route MUST apply the naming rules on **creation only**. Reading and
deleting MUST keep working for every context that exists, including shapes that predate a rule.

So a naming rule added later cannot stop anyone from reading or deleting a context that already
exists. [`SPS-CTX-013`](../core/contexts.md#SPS-CTX-013) needs no such protection. A path that
cannot be addressed was never a context, so nothing exists to read or delete.

## 3. Lifecycle

<a id="SPS-CTX-015"></a>
**`SPS-CTX-015`** — `PUT {pod}/_system/contexts/{path}` MUST create the context at that IRI. The
request body is OPTIONAL; where present it MAY carry a human-readable `label`, a `description`, and
a `public` flag.

<a id="SPS-CTX-027"></a>
**`SPS-CTX-027`** — A first creation MUST make the context private when the request has no `public`
flag, including a request without a body.

A missing flag is no explicit choice ([`SPS-CTX-030`](../core/contexts.md#SPS-CTX-030)). The rule
binds to the request, so a choice made elsewhere in advance cannot make the new context public.

<a id="SPS-CTX-016"></a>
**`SPS-CTX-016`** — `PUT` MUST be idempotent. Creating a context that already exists MUST answer
`200` with the existing context and MUST NOT alter it. A first creation MUST answer `201`.

Two callers creating the same context concurrently both get their post-condition, so the loser of
that race is `200` and not an error.

<a id="SPS-CTX-037"></a>
**`SPS-CTX-037`** — Successful Context PUT responses (`200` and `201`) MUST return the registry RDF
description defined by [`SPS-CTX-031`](../core/contexts.md#SPS-CTX-031) and
[`SPS-CTX-032`](../core/contexts.md#SPS-CTX-032), using their content negotiation and
[`SPS-CTX-036`](../core/contexts.md#SPS-CTX-036)'s cache isolation. The server MUST establish that
an acceptable success representation can be returned before creating the Context; unsatisfiable
`Accept` MUST return `406` without creation. The optional JSON creation input and the create-only
`201`/`200` effects remain those of `SPS-CTX-015`, `SPS-CTX-016` and `SPS-CTX-027`.

This response representation does not make PUT a general RDF update or add conditional writes.
A client reads the registry with GET for its validator and conditional-read contract.

<a id="SPS-CTX-017"></a>
**`SPS-CTX-017`** — `DELETE {pod}/_system/contexts/{path}` MUST remove the context together with
its statements, and MUST answer `204` on successful deletion.

The grants anchored at the context go with it, and a context re-created at the same IRI does not
bring them back ([`SPS-GRANT-017`](../core/grants.md#SPS-GRANT-017)). Another module may rest more
on a context: [`SPS-MEDIA-021`](media.md#SPS-MEDIA-021) removes its media assignments.

<a id="SPS-CTX-018"></a>
**`SPS-CTX-018`** — Deletion MUST NOT cascade into sub-contexts. Deleting `R` leaves `R/sub` in
place.

Deleting `family` removes its statements, the grants anchored at it and, with the media module, its
media assignments. It leaves `family/trip` in place, because a sub-context is a context of its own.
It also leaves statements in other contexts that mention `family`. They are data in those contexts.

<a id="SPS-CTX-019"></a>
**`SPS-CTX-019`** — `PUT` and `DELETE` MUST require the pod owner, or `manage` that reaches the
target context ([`SPS-GRANT-007`](../core/grants.md#SPS-GRANT-007)).

Authorization failures follow [`SPS-CORE-018`](../core/index.md#SPS-CORE-018). A pod can also
require the person's approval for a creation or a deletion. It then answers as
[`SPS-AUTH-069`](../core/auth.md#SPS-AUTH-069) says.

A caller whose only grant is `family#manage` can delete the private context `family` and its
statements ([`SPS-CTX-017`](#SPS-CTX-017)). The caller cannot read those statements. Deleting a
context is administration of the context, not a write into it, so it needs no write grant.

For example, an authenticated caller without `manage` reaching `family/trip` receives `403` for a
well-formed `PUT`, whether `family/trip` exists or not.

An authorized caller deleting its only visible context receives `204`, whether or not the pod
contains other contexts. The owner can create a new context even after the registry becomes empty.
