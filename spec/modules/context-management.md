# Module: Context management

**Optional.** Everything in this chapter binds only an implementation that advertises the module IRI
`https://schema.sempods.org/module/context-management` at the conformance endpoint
([`SPS-CORE-005`](../core/index.md#SPS-CORE-005)). Contexts themselves are core
([`../core/contexts.md`](../core/contexts.md)); what is optional is a client-facing surface for
**creating, changing and deleting** them.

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

A caller whose `manage**` reaches `projects` can create `projects/alpha`. It cannot create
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

So a naming rule added later cannot stop anyone from reading, replacing or deleting a context that
already exists. [`SPS-CTX-013`](../core/contexts.md#SPS-CTX-013) needs no such protection. A path
that cannot be addressed was never a context, so nothing exists to read or delete.

## 3. Lifecycle

A caller whose `manage**` reaches `family` can create `family/trip`, give it a label, make it public
or private, and delete it. `PUT` creates the context, or replaces its label, description and public
flag, as RFC 9110 defines `PUT`. `DELETE` removes the context.

<a id="SPS-CTX-015"></a>
**`SPS-CTX-015`** — `PUT {pod}/_system/contexts/{path}` MUST create the context at that IRI, or
replace the `label`, `description` and `public` of the existing context with those of the request.
The request body is OPTIONAL; where present it MAY carry a human-readable `label`, a
`description`, and a `public` flag.

<a id="SPS-CTX-027"></a>
**`SPS-CTX-027`** — A `PUT` without a `public` flag MUST leave the context private, whether it
creates the context or replaces it. This includes a request without a body.

A missing flag is no explicit choice ([`SPS-CTX-030`](../core/contexts.md#SPS-CTX-030)). The rule
binds to the request, so a choice made elsewhere in advance cannot make the context public. A
public context becomes private again when a replacement omits the flag.

<a id="SPS-CTX-016"></a>
**`SPS-CTX-016`** — `PUT` MUST be idempotent. A first creation MUST answer `201`, and a replacement
MUST answer `200`. A replacement MUST clear a `label` or a `description` that the request omits. A
replacement MUST NOT change the context's statements or the grants anchored at it.

A replacement changes only what an earlier `PUT` set, so sub-contexts stay as they were too. Two
callers who send `PUT` for the same context without a precondition both succeed, and the later
request wins.

<a id="SPS-CTX-040"></a>
**`SPS-CTX-040`** — On a context `PUT`, the server MUST evaluate `If-Match` and `If-None-Match: *`
when supplied, as specified in [RFC 9110 §13](https://www.rfc-editor.org/rfc/rfc9110.html#section-13).
Tag comparisons use the strong ETag of the selected registry representation
([`SPS-CTX-035`](../core/contexts.md#SPS-CTX-035)). The server MUST return `412` if a precondition
evaluates to false.

To create a context only if it is absent, send `If-None-Match: *`. A `412` means it already exists.
To replace a context only if it exists, send `If-Match: *`. The pod checks authorization before
preconditions ([`SPS-CORE-018`](../core/index.md#SPS-CORE-018)).

To change `public` and keep an untagged label or description, read the registry description with
`GET` and copy the string values into the `PUT` body with the new flag. Use
`Accept: application/ld+json` on both requests and send the ETag from `GET` in `If-Match`.
If a registry label or description is `"Aufgaben"@de`, the JSON input can carry only `"Aufgaben"`.
A replacement can lose the language tag.

<a id="SPS-CTX-037"></a>
**`SPS-CTX-037`** — Successful `PUT` responses (`200` and `201`) MUST return the registry RDF
description defined by [`SPS-CTX-031`](../core/contexts.md#SPS-CTX-031) and
[`SPS-CTX-032`](../core/contexts.md#SPS-CTX-032), using their content negotiation and
[`SPS-CTX-036`](../core/contexts.md#SPS-CTX-036)'s cache isolation. The server MUST establish that
an acceptable success representation can be returned before it creates or changes the context. An
unsatisfiable `Accept` MUST return `406`, and the context stays as it was.

The response describes the context after the request. It carries no `ETag`, because RFC 9110
§9.3.4 forbids a validator when the stored state differs from the request body. A client reads the
context with `GET` to get the validator for a later `If-Match`.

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
**`SPS-CTX-019`** — `PUT` and `DELETE` MUST require the pod owner, or `manage**` that reaches the
target context ([`SPS-GRANT-007`](../core/grants.md#SPS-GRANT-007)).

Authorization failures follow [`SPS-CORE-018`](../core/index.md#SPS-CORE-018). A pod can also
require the person's approval for a creation, a replacement or a deletion. It then answers as
[`SPS-AUTH-069`](../core/auth.md#SPS-AUTH-069) says. Making a context public or private is a
replacement, so it needs the same authority as creating the context.

A caller whose only grant is `family#manage**` can make `family` public or delete it along with its
statements ([`SPS-CTX-017`](#SPS-CTX-017)). While `family` is private, reading its statements
requires separate read authority. Once `family` is public, anyone can read them without credentials
([`SPS-GRANT-031`](../core/grants.md#SPS-GRANT-031)). Replacing and deleting a context are
administration of the context, not writes into it, so they need no write grant.

For example, an authenticated caller without `manage**` reaching `family/trip` receives `403` for a
well-formed `PUT`, whether `family/trip` exists or not.

An authorized caller deleting its only visible context receives `204`, whether or not the pod
contains other contexts. The owner can create a new context even after the registry becomes empty.

The cases below start from the same state. The context `notes` exists, is private and has the label
`Notes`. It holds statements, and Bob holds the grant `notes#read`. The caller holds `notes#manage**`
unless a row says otherwise.

| Request | Outcome |
|---|---|
| `PUT notes` with `{"label": "Notes", "public": true}` | `200`. The registry shows `sps:public true`, and a caller without a credential reads the statements in `notes` ([`SPS-CTX-015`](#SPS-CTX-015), [`SPS-GRANT-031`](../core/grants.md#SPS-GRANT-031)). |
| After that, `PUT notes` with `{"label": "Notes"}` | `200`. The context is private again. A caller without a credential and a token with only `public-read` no longer read it ([`SPS-CTX-027`](#SPS-CTX-027), [`SPS-GRANT-020`](../core/grants.md#SPS-GRANT-020)). |
| `PUT notes` with `{"public": false}`, or without a body | `200`. The registry has no `rdfs:label` any more. The statements and Bob's grant stay ([`SPS-CTX-016`](#SPS-CTX-016)). |
| `PUT notes` with `If-None-Match: *` | `412`. Nothing changes ([`SPS-CTX-040`](#SPS-CTX-040)). |
| `PUT notes/archive` with `If-None-Match: *`, where `notes/archive` does not exist | `201`. The context is created ([`SPS-CTX-040`](#SPS-CTX-040)). |
| The label changes after a JSON-LD `GET`. `PUT notes` requests JSON-LD and sends the earlier ETag in `If-Match`. | `412`. Nothing changes ([`SPS-CTX-040`](#SPS-CTX-040)). |
| `PUT notes` requesting JSON-LD with its current JSON-LD ETag in `If-Match` | `200`. The replacement is applied ([`SPS-CTX-040`](#SPS-CTX-040)). |
| `PUT notes` requesting N-Quads with the current JSON-LD ETag in `If-Match` | `412`. The tag belongs to the JSON-LD representation ([`SPS-CTX-040`](#SPS-CTX-040)). |
| `PUT notes` with `If-Match: *`; then `PUT notes/archive` with `If-Match: *` | `200` for `notes`, which exists. `412` for `notes/archive`, which does not, and nothing is created ([`SPS-CTX-040`](#SPS-CTX-040)). |
| Bob sends `PUT notes` or `PUT notes/archive`, with or without a precondition | `403`. The answer is the same whether the context exists ([`SPS-CTX-019`](#SPS-CTX-019), [`SPS-CORE-018`](../core/index.md#SPS-CORE-018)). |
| The pod requires the person's approval; `PUT notes` with a token the person authorized | `401` with `insufficient_user_authentication`. The client starts an interactive authorization and sends the same `PUT` with the new token, which gives `200` ([`SPS-AUTH-069`](../core/auth.md#SPS-AUTH-069)). |
| The pod requires the person's approval; `PUT notes` from a service client | `403`. A service has no person who could approve ([`SPS-AUTH-069`](../core/auth.md#SPS-AUTH-069)). |
