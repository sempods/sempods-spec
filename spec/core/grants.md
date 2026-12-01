# Grants

What a caller may do with a context: read it, write it, or administer it. A grant is policy the
pod keeps on the server. An application receives the part of a person's grants that the person
agrees to, and the pod enforces the result on every request.

**Status: this text decides, and can still change.** See [`../../GOVERNANCE.md`](../../GOVERNANCE.md).

Profiles: RFC 6749 (for what a *scope* is, and is not) and
[OpenID Connect Core 1.0 §3.1.2.6](https://openid.net/specs/openid-connect-core-1_0.html#AuthError)
(for `consent_required`). Error codes are [`index.md`](index.md) §5. Contexts are
[`contexts.md`](contexts.md).

## 1. Grants and scopes

Both say something about permission, and they are different things.

| | Where it lives | Example |
|---|---|---|
| **Grant** | server-side policy, never in a token | `notes#read`, `family#write**`, `family#manage` |
| **Feature scope** ([RFC 6749 §3.3](https://www.rfc-editor.org/rfc/rfc6749#section-3.3)) | the access token's `scope` claim ([`SPS-AUTH-029`](auth.md#SPS-AUTH-029)) | `public-read` |

`offline_access` is requested as a scope too, but asks for a refresh token rather than for authority,
so it is no feature scope ([`SPS-AUTH-059`](auth.md#SPS-AUTH-059)).

<a id="SPS-GRANT-001"></a>
**`SPS-GRANT-001`** — A **grant** is durable server-side policy on one context, or on all contexts
of a pod (§2). An implementation MUST NOT place a grant inside an access token, and MUST NOT treat
a token's contents as the authorization decision for a context.

<a id="SPS-GRANT-002"></a>
**`SPS-GRANT-002`** — An implementation MUST decide each authenticated request by the grants
current for the **pair** of the verified client identifier and the verified subject.

So two applications acting for the same person can hold different grants. For a service token the
subject is the client ([`SPS-AUTH-017`](auth.md#SPS-AUTH-017)), and the pair is one identity.
[`SPS-MCP-008`](../modules/mcp.md#SPS-MCP-008) states the same pair for the agent surface.

<a id="SPS-GRANT-003"></a>
**`SPS-GRANT-003`** — A grant that is revoked MUST take effect on the caller's next request. An
implementation MUST NOT let an already-issued access token retain access for the remainder of its
lifetime.

## 2. Permissions

A grant gives one of five permissions on a context `R`:

| Permission on `R` | Reads | Writes | Administers |
|---|---|---|---|
| `read` | `R` | — | — |
| `read**` | `R` and below | — | — |
| `write` | `R` | `R` | — |
| `write**` | `R` and below | `R` and below | — |
| `manage` | — | — | `R` and below |

This chapter writes a grant as `<context-iri>#<permission>`, and shortens the context IRI to its
path: `notes#read` is `read` on `{pod}/_system/contexts/notes`. The notation is for reading. How an
implementation stores grants, and how an administration interface spells them, is its own choice.

<a id="SPS-GRANT-005"></a>
**`SPS-GRANT-005`** — A grant MUST name a canonical context IRI inside the pod's base URL, or the
pod's context namespace `{pod}/_system/contexts` for `manage` on every context of the pod. An
implementation MUST refuse a grant that names anything else, including the pod's base URL, and MUST
refuse `read`, `read**`, `write` and `write**` on the context namespace.

<a id="SPS-GRANT-006"></a>
**`SPS-GRANT-006`** — A grant's permission MUST be exactly one of `read`, `read**`, `write`,
`write**` and `manage`. An implementation MUST refuse any other permission. `**` is part of the
permission, not a pattern; an implementation MUST NOT interpret wildcards.

| Grant | Valid? |
|---|---|
| `family#write**` | yes |
| `{pod}/_system/contexts#manage` | yes: administers every context of the pod |
| `{pod}/_system/contexts#read**` | no: that would read the whole pod |
| `{pod}#manage`, `{pod}/_system#manage` | no: not a context and not the context namespace |
| `family#manage**`, `family#*` | no: not a permission |

## 3. Reach

<a id="SPS-GRANT-007"></a>
**`SPS-GRANT-007`** — A `read` or `write` grant on `R` MUST reach `R` only. A `read**`, `write**` or
`manage` grant on `R` MUST reach `R` and every context whose IRI begins with `R` followed by `/`.
An implementation MUST NOT let a grant reach a context that merely shares a string prefix with `R`.
`manage` on the context namespace MUST reach every context of the pod.

`tasks#write**` reaches `tasks` and `tasks/inbox`, not `tasks-private`. `tasks#write` reaches
`tasks` alone. The read path, the write path and context management all ask this one question and
have to get the same answer.

<a id="SPS-GRANT-033"></a>
**`SPS-GRANT-033`** — Reach is a rule over context IRIs. A grant MUST reach a context within its
reach whether or not that context is registered, including a context created after the grant.

`family#write**` writes to `family/trip` created a year after the grant. `family#manage` can create
`family/trip` in the first place, because the context it names does not exist yet at that moment.

<a id="SPS-GRANT-008"></a>
**`SPS-GRANT-008`** — Where an implementation lists the contexts a grant reaches — to report what a
caller may read, write or administer, or what an application holds — it MUST list registered
contexts only.

Authorizing a named target and listing what a grant reaches are different questions:
[`SPS-GRANT-033`](#SPS-GRANT-033) answers the first for contexts that do not exist yet, and this
requirement keeps such contexts out of every list.

## 4. What a permission allows

<a id="SPS-GRANT-009"></a>
**`SPS-GRANT-009`** — Within its reach, each permission MUST allow exactly what the table in §2
gives it: `read` and `read**` allow reading; `write` and `write**` allow reading and writing;
`manage` allows administration and, by itself, neither reading nor writing.

Somebody who should administer a space and use its data holds both, for example `family#write**`
and `family#manage`. Administration covers:

- listing the grants on contexts within reach, and who holds them;
- adding and withdrawing those grants ([`SPS-GRANT-034`](#SPS-GRANT-034),
  [`SPS-GRANT-036`](#SPS-GRANT-036));
- creating and deleting contexts within reach, where the
  [context-management module](../modules/context-management.md) is offered.

<a id="SPS-GRANT-034"></a>
**`SPS-GRANT-034`** — Whatever interface an implementation offers for administering grants, it
MUST let a caller list, add and withdraw only grants whose context lies within the caller's
`manage` reach. `manage` on the context namespace also reaches grants on the namespace itself.

<a id="SPS-GRANT-036"></a>
**`SPS-GRANT-036`** — Such an interface MUST NOT let a `manage` holder add to or widen an
application's delegation. A delegation widens only through the person's consent
([`SPS-GRANT-013`](#SPS-GRANT-013)); a manager may withdraw one within its reach.

| Holder of | Request | Outcome |
|---|---|---|
| `family#manage` | withdraw Bob's `family/kids#read**` | allowed |
| `family/kids#manage` | withdraw a grant on `family` | refused: `family` is outside its reach |
| `family#manage` | add `family/trip#write` for Carol | allowed |
| `{pod}/_system/contexts#manage` | withdraw Dan's `{pod}/_system/contexts#manage` | allowed |
| `notes#read` | withdraw a grant on `notes` | refused: `read` administers nothing |
| `family#manage` | add `family#write` to an application acting for Carol | refused: only Carol's consent widens it |

[Web Access Control](https://solid.github.io/web-access-control-spec/) has similar ideas:
`manage` is close to `acl:Control`, and `**` to `acl:default`. There, a child's policy replaces the
inherited one; here, grants add up. That difference is why this chapter defines its own permissions.

## 5. Who holds what

<a id="SPS-GRANT-011"></a>
**`SPS-GRANT-011`** — The pod owner MUST be allowed to read, write and administer every context of
that pod, registered or not, without a stored grant. An implementation MUST NOT require the owner's
grants to be stored or granted.

An owner's write to an absent context therefore keeps the operation's missing-target behavior.
Applications acting for the owner still receive only what they were delegated
([`SPS-GRANT-013`](#SPS-GRANT-013)).

<a id="SPS-GRANT-012"></a>
**`SPS-GRANT-012`** — An identity other than the pod owner MUST hold on a pod only the grants
given to that identity on that pod. Without one it MUST NOT read, write or administer any context
there, except through public read (§7).

<a id="SPS-GRANT-013"></a>
**`SPS-GRANT-013`** — What an application receives MUST be the intersection of what it requested,
what the person approved at consent, and what the person **effectively holds**:

```
granted = requested ∩ approved ∩ person's effective permissions
```

<a id="SPS-GRANT-028"></a>
**`SPS-GRANT-028`** — An implementation MUST take that intersection per permission and over reach,
not over grant strings, and MUST keep the result as grants, so that it follows contexts created
later.

| The person holds | The application asks for | It receives |
|---|---|---|
| `notes#write`, `notes#read**` | `notes#write**` | `notes#write`, `notes#read**` |
| `notes#write**` | `notes/work#write` | `notes/work#write` |
| `family#manage` | `{pod}/_system/contexts#manage` | `family#manage` |
| `family#manage` | `family/kids#manage` | `family/kids#manage` |
| `family#manage` | `family-archive#manage` | nothing: a sibling with the same prefix |

<a id="SPS-GRANT-030"></a>
**`SPS-GRANT-030`** — An implementation MUST NOT require an application to be installed or
pre-registered with the pod before a person may delegate to it.

<a id="SPS-GRANT-035"></a>
**`SPS-GRANT-035`** — An implementation MUST NOT require the authorizing person to be the pod
owner.

<a id="SPS-GRANT-014"></a>
**`SPS-GRANT-014`** — Where the intersection allows neither reading, writing nor administration,
and no public context is available, the authorization flow MUST fail with `consent_required`. An
implementation MUST NOT answer `access_denied` in that case.

`consent_required` tells the client to ask again, differently; `access_denied` tells it to stop. A
delegation of `manage` on an empty pod is not empty: it allows creating the first context.

## 6. Narrowing and widening

<a id="SPS-GRANT-015"></a>
**`SPS-GRANT-015`** — When what a person effectively holds on a pod narrows — a grant is
withdrawn, a context is deleted, or the person stops being the pod owner — an implementation MUST
recompute the intersection of every application delegation the person authorized, and MUST keep
only what the person still holds.

An application was given `notes#write**`. The person now holds `notes#write` and `notes#read**`, so
the application keeps those two. If the person holds nothing on `notes` any more, the application
keeps nothing there. When the pod changes owner, a console the former owner delegated keeps only
what the former owner's explicit grants still give.

<a id="SPS-GRANT-017"></a>
**`SPS-GRANT-017`** — However a context is deleted, the grants on it MUST go with it, application
delegations included. A context created later at the same IRI MUST NOT bring them back.

<a id="SPS-GRANT-018"></a>
**`SPS-GRANT-018`** — A narrowing that happens while a consent is being completed MUST still reach
the delegation that consent stores. Where the result then fails
[`SPS-GRANT-014`](#SPS-GRANT-014), the authorization server MUST answer `consent_required`.

<a id="SPS-GRANT-019"></a>
**`SPS-GRANT-019`** — Widening a person's grants MUST NOT widen an application retroactively. An
application receives more only through a fresh consent.

If the person above later holds `notes#write**` again, the application stays at `notes#write` and
`notes#read**` until the person consents again.

## 7. `public-read`

<a id="SPS-GRANT-031"></a>
**`SPS-GRANT-031`** — A caller presenting **no credential at all** MUST be able to read the pod's
public contexts, over every read surface this specification defines. An implementation MUST NOT
require authentication for a public read.

<a id="SPS-GRANT-032"></a>
**`SPS-GRANT-032`** — An unauthenticated caller's readable set MUST be exactly the pod's public
contexts — no more, and not empty because no token was presented.

<a id="SPS-GRANT-020"></a>
**`SPS-GRANT-020`** — `public-read` is a **scope**, not a grant. It MUST travel in the access token,
and it MUST be additive: where present, the pod's currently public contexts are unioned into the
caller's readable set on top of the grants resolved from storage.

`public-read` is what an authenticated caller adds to its own grants. It is not what makes public
data public: that is [`SPS-GRANT-031`](#SPS-GRANT-031).

## 8. Enforcement

<a id="SPS-GRANT-023"></a>
**`SPS-GRANT-023`** — An implementation MUST enforce grants on the server. It MUST NOT rely on a
client restricting its own requests, and MUST NOT trust a client-supplied statement about which
contexts a request should touch.

<a id="SPS-GRANT-024"></a>
**`SPS-GRANT-024`** — A read MUST return statements only from contexts the caller may read.

<a id="SPS-GRANT-025"></a>
**`SPS-GRANT-025`** — A write MUST change statements only in the context it targets.

<a id="SPS-GRANT-026"></a>
**`SPS-GRANT-026`** — The statements parsed from a write request MUST concern the target resource
only. An implementation MUST reject a request carrying statements about other subjects alongside it.

A write names its one context itself ([`SPS-CRUD-007`](lod-crud.md#SPS-CRUD-007)); there is no
default. On an operation that needs authentication, a missing or rejected token answers `401`, and
a valid one without the needed authority `403` ([`SPS-CORE-014`](index.md#SPS-CORE-014),
[`SPS-CORE-015`](index.md#SPS-CORE-015)). A read never reveals what the caller may not see: it
answers as if the data were absent ([`SPS-CORE-017`](index.md#SPS-CORE-017)).
