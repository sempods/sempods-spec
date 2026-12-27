# Contexts

A **context** is a named graph in a pod. It is also the unit of permission: a caller reads, writes
or administers a context as a whole. For example, a caller with `notes#read` reads every statement in
`notes` and none in the private context `contacts`. This chapter says what a context is, what its IRI
may look like, how a caller finds the contexts it may use, and how the control plane stays out of
the data path.

Creating, changing and deleting contexts is a separate, optional surface:
[`../modules/context-management.md`](../modules/context-management.md). The rules here hold however
a context came into existence, including contexts a pod provisions outside that module.

**Status: this text decides, and can still change.** See [`../../GOVERNANCE.md`](../../GOVERNANCE.md).

Profiles: RDF 1.1 (named graphs). Registry representations use the graph vocabulary from
[SPARQL Service Description, 21 March 2013, §3](https://www.w3.org/TR/2013/REC-sparql11-service-description-20130321/#vocab),
[RDF Schema 1.1, 25 February 2014](https://www.w3.org/TR/2014/REC-rdf-schema-20140225/) and
[DCMI Terms, 20 January 2020](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/2020-01-20/).
Only their term meanings are used; no service-description endpoint is required.
[RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) §§8.8, 12 and 13 govern negotiated registry
representations, validators and conditional reads; [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html)
governs caching. Error codes are [`index.md`](index.md) §5.

## 1. The boundary

<a id="SPS-CTX-001"></a>
**`SPS-CTX-001`** — Every statement stored in a pod MUST belong to exactly one context. There is no
unassigned statement and no statement in two contexts at once.

<a id="SPS-CTX-002"></a>
**`SPS-CTX-002`** — A context MUST be identified by its full canonical IRI. An implementation MUST
NOT expose an internal identifier in its place, and MUST NOT require a client to construct one.

How a pod stores a context is its own choice. It may keep one context in several internal graphs.
A client sees one named graph per context. Its name is the context IRI.

How a pod decides who may do what is its own choice too. It may keep grants, ACP policies, roles or
groups. Clients see the result as permissions on contexts ([`grants.md`](grants.md)).

A caller that writes without naming a context writes to its default context. For example, Alice
places a notes app in `family/notes` at consent, so the app's statements land there.

<a id="SPS-CTX-039"></a>
**`SPS-CTX-039`** — The pod MUST determine at most one default context for each caller at a time.
A default context MUST be a registered context. Where the pod has exactly one registered context,
that context MUST be the default context of every caller.

The pod may use one default context for every caller, or one per application, for example the one
the person chooses at consent. A client does not need to know its default context, and the contract
does not tell it. [`SPS-CRUD-007`](lod-crud.md#SPS-CRUD-007)
says how a write uses it.

## 2. Context IRIs

The contexts of a pod live in one namespace, and their names are otherwise free:

```
{pod}/_system/contexts/contacts
{pod}/_system/contexts/projects/alpha
{pod}/_system/contexts/events/public
```

<a id="SPS-CTX-004"></a>
**`SPS-CTX-004`** — Context IRIs MUST live under `{pod}/_system/contexts/`. A context is
control-plane state, so it inherits the reserved area's protection rather than needing a rule of its
own.

<a id="SPS-CTX-010"></a>
**`SPS-CTX-010`** — A context path MUST NOT contain the segment `_system`, anywhere in it.

It is held free so that a context IRI can later carry `<context-iri>/_system/<operation>` for
per-context operations.

<a id="SPS-CTX-013"></a>
**`SPS-CTX-013`** — A context path MUST be one that can be addressed again. Specifically, it MUST
NOT contain an empty segment, a relative segment (`.` or `..`), a percent-encoded character, a
fragment, or a query, and MUST be one an implementation's URI parser can parse.

Each of these produces a registry entry no route can reach. Percent-encoding is the one that looks
harmless: both producers receive the path already decoded, so a stored `foo%23bar` is only ever
asked for as `foo#bar` — which is refused — and `foo%2Fbar` as `foo/bar`, which finds a different
entry.

A context IRI is permanent ([`SPS-CTX-002`](#SPS-CTX-002)), so its name should not carry anything
that can change. Who owns the pod, who works in a context and who may use it all change. A name such
as `alice-notes` or `apps/sync` stays when Alice leaves or another service takes over.

<a id="SPS-CTX-030"></a>
**`SPS-CTX-030`** — A context MUST be private unless it was made public by an explicit choice. This
holds however the context came into existence, including provisioning outside any interface this
specification defines.

Pods are isolated by default (`AGENTS.md` §"Non-negotiable invariants"), and a context becomes
readable without a grant because somebody said so — never because nobody said anything.

## 3. Discovery

A caller asks the catalogue `{pod}/_system/contexts` which contexts it can use, and what it may do
with each. A caller with `notes#read`, `notes#write` and `family#manage**` sees `notes` as readable
and writable, and `family` and every registered context below it as manageable.

<a id="SPS-CTX-021"></a>
**`SPS-CTX-021`** — `GET {pod}/_system/contexts` MUST return the caller's catalogue.

<a id="SPS-CTX-024"></a>
**`SPS-CTX-024`** — `GET {pod}/_system/contexts/{path}` MUST return the registry description of a
context the caller can see. A caller can see a context it may read, and one its `manage**` reaches.
For any other caller, including one that may only write the context, the pod MUST answer as it does
for an absent context.

An application with only `inbox#write` finds the IRI of `inbox` in the catalogue. The label and the
description of `inbox` stay hidden from it.

Take context IRIs from the catalogue or another pod response, and pass the full IRI in `?context=`.
This keeps client code independent of how a pod names its contexts. Read permissions from the
catalogue too; an access token carries no grants ([`SPS-GRANT-001`](grants.md#SPS-GRANT-001)).

### RDF representations

Let C be a Context IRI and L be `{pod}/_system/contexts`. The response describes registry state;
resource reads remain the separate surface for ordinary statements about those IRIs.

<a id="SPS-CTX-031"></a>
**`SPS-CTX-031`** — Successful GET responses for L and C MUST represent registry RDF using the
canonical JSON-LD shape and content negotiation of [`SPS-CRUD-023`](lod-crud.md#SPS-CRUD-023),
[`SPS-CRUD-024`](lod-crud.md#SPS-CRUD-024), [`SPS-CRUD-026`](lod-crud.md#SPS-CRUD-026) and
[`SPS-CRUD-027`](lod-crud.md#SPS-CRUD-027). N-Quads MUST express the same RDF in its default graph.
JSON-LD `@type` values MUST be arrays of absolute IRIs. These responses MUST NOT use the legacy `Context` or `ContextList` JSON envelopes.

<a id="SPS-CTX-032"></a>
**`SPS-CTX-032`** — A Context description MUST identify C as `sd:NamedGraph`, have exactly one
`sd:name` equal to C, and have exactly one Boolean `sps:public` expressing its registry public-read
setting, using a native JSON Boolean value in JSON-LD. It MUST include the registry's label and description, when present, as `rdfs:label` and
`dcterms:description` string literals; a known creation time as `dcterms:created` with datatype
`xsd:dateTime`; and an `rdfs:seeAlso` IRI `{pod}/_system/resources/{base64url(C)}` using UTF-8 and
[`SPS-CRUD-005`](lod-crud.md#SPS-CRUD-005). It MUST NOT include caller permissions, stored policy
rules or ordinary statements about C. Clients MUST tolerate additional descriptive predicates.

Prefixes in this section have their published RDF meanings; `sps:` is
`https://schema.sempods.org/`. `rdfs:seeAlso` asserts relevance, not data existence, equivalence or
authority. Its construction needs no read of the ordinary data. Following it can return `404` even
when the registry description is visible. Known timestamps are reported, not invented.

<a id="SPS-CTX-033"></a>
**`SPS-CTX-033`** — A catalogue MUST identify L as `sd:GraphCollection` and link every registered
Context this caller may read, write or administer with `sd:namedGraph`. Its caller permissions MUST
be direct `sps:readableContext`, `sps:writableContext` and `sps:manageableContext` IRI relationships
from L to those Contexts. The sets MUST be complete, with no absent Contexts or hypothetical
descendants; empty sets have no RDF triples. The catalogue MUST NOT embed the individual Context
descriptions. An empty catalogue MUST still return `200` with L's identity and collection type.

<a id="SPS-CTX-034"></a>
**`SPS-CTX-034`** — The catalogue MUST report the current effective permissions of the requesting
client, after its delegation limits and with public read where it applies to the request.
`sps:readableContext` MUST hold
the contexts it may read, `sps:writableContext` those it may write, and `sps:manageableContext`
those its `manage**` reaches ([`grants.md`](grants.md) §3). The catalogue MUST NOT report a person's
broader rights to an application acting for that person.

| Caller holds | `notes` | `family` | `family/kids` |
|---|---|---|---|
| `notes#read`, `notes#write` | readable, writable | — | — |
| `notes#write` | writable | — | — |
| `family#manage**` | — | manageable | manageable |
| `family#manage**`, `family#read` | — | readable, manageable | manageable |
| no credential; `notes` is public | readable | — | — |
| a token with `public-read` and no grants; `notes` is public | readable | — | — |
| a token without grants or `public-read`; `notes` is public | — | — | — |

The last three rows follow [`grants.md`](grants.md) §7.

A context appears in the catalogue when the caller has at least one of the three relationships to
it. It does not need to hold any data. An invalid credential still answers `401` under the
authentication contract.

<a id="SPS-CTX-038"></a>
**`SPS-CTX-038`** — A client MUST treat the catalogue as information about this response, not as
permission for a later request.

The pod decides each request on its current grants ([`SPS-GRANT-002`](grants.md#SPS-GRANT-002),
[`SPS-GRANT-003`](grants.md#SPS-GRANT-003), [`SPS-GRANT-023`](grants.md#SPS-GRANT-023)). Suppose
Alice revokes a caller's `notes#read` after it fetched the catalogue. From its next request on, the
caller cannot read `notes`, whatever catalogue it holds.

<a id="SPS-CTX-035"></a>
**`SPS-CTX-035`** — Successful registry and catalogue GET responses MUST supply strong ETags and
support `If-None-Match` under RFC 9110. The server MUST establish current authorization and the normal
response status before evaluating a conditional read. Hidden and absent individual Contexts MUST
both return indistinguishable `404` responses, including bodies, links and validators; a previously
visible but now hidden Context MUST NOT return `304`. Individual tags MUST describe the registry
representation, independently of graph contents or ordinary assertions about C. A catalogue tag
MUST change when its represented membership or permissions change.

<a id="SPS-CTX-036"></a>
**`SPS-CTX-036`** — Registry responses, including errors, MUST NOT be reused across caller/client
authorization contexts or without current authorization. Any stored response MUST preserve that
isolation and representation freshness under RFC 9111. A request validator MUST NOT extend access
or disclose a hidden Context.

`Cache-Control: no-store` on all registry responses is one sufficient strategy. Private storage with
mandatory revalidation can also satisfy the guarantees when cache selection distinguishes the
credential/authorization inputs and negotiated variants. These are alternatives; neither storage
layout nor one specific cache-header combination is prescribed.

The [registry representation cases](../../docs/guides/context-registry.md) illustrate descriptions,
empty and permission-bearing catalogues, conditional reads and authority separation.

## 4. `_system` is protected, not undescribable

This is the distinction most likely to be lost, and losing it costs the model.

<a id="SPS-CTX-025"></a>
**`SPS-CTX-025`** — Control-plane state MUST NOT be reachable through the data path. No RDF write —
CRUD or otherwise — may create, alter or delete a context, a grant or a registration.

<a id="SPS-CTX-026"></a>
**`SPS-CTX-026`** — A statement whose subject is a `_system` IRI MUST be treated as ordinary data.
An implementation MUST NOT refuse it on the grounds of its subject.

A pod may hold `<{pod}/_system/contexts/contacts> rdfs:label "Privat"` exactly as it holds statements
about `did:web:bob.example` or about another pod's resources. What a statement is *about* is
independent of where it is stored; the writable context is the authorization boundary, and the
subject IRI never is.

So: ask `GET {pod}/_system/contexts/{path}` what a context **is**, and the resource routes what
anyone has **said about** it. Reading the second as the first is the error this section exists to
prevent — no amount of RDF about a context IRI changes the context.
