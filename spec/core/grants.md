# Grants

A grant says what someone may do with a context. For example, `notes#read` lets its holder read
the context `notes`. A person can pass part of their grants on to an application. The pod checks
the grants on every request.

**Status: this text decides, and can still change.** See [`../../GOVERNANCE.md`](../../GOVERNANCE.md).

This chapter uses [RFC 6749 §3.3](https://www.rfc-editor.org/rfc/rfc6749#section-3.3) for scopes
with the [token response exception](auth.md#SPS-AUTH-073). It uses
[OpenID Connect Core 1.0 §3.1.2.6](https://openid.net/specs/openid-connect-core-1_0.html#AuthError)
for `consent_required`. Error codes are in [`index.md`](index.md) §5. Contexts are described in
[`contexts.md`](contexts.md).

## 1. Grants and scopes

The pod keeps grants on its server. An access token never contains them. Instead, a token carries
feature scopes such as `public-read`. A pod can name an application's current grants
[beside the token](auth.md#SPS-AUTH-083), in the token response.

| | Where it lives | Example |
|---|---|---|
| **Grant** | on the pod's server | `notes#read`, `family#write**`, `family#manage**` |
| **Feature scope** | in the access token's `scope` claim ([`SPS-AUTH-029`](auth.md#SPS-AUTH-029)) | `public-read` |

A client can also request `offline_access`. It asks for a refresh token and gives no access to any
context ([`SPS-AUTH-059`](auth.md#SPS-AUTH-059)).

<a id="SPS-GRANT-001"></a>
**`SPS-GRANT-001`** — The pod MUST NOT put a grant in an access token.

<a id="SPS-GRANT-037"></a>
**`SPS-GRANT-037`** — The pod MUST NOT use the contents of an access token as the authorization
decision for a context.

<a id="SPS-GRANT-038"></a>
**`SPS-GRANT-038`** — The pod MUST keep a grant until it is withdrawn or its context is deleted.

A grant given yesterday still applies after the pod restarts. How the pod stores it is its own
choice.

<a id="SPS-GRANT-002"></a>
**`SPS-GRANT-002`** — The pod MUST authorize an authenticated request by the current grants of
the **pair** of verified client identifier and verified subject.

So two applications acting for the same person can hold different grants. In a service token, the
client and the subject are the same service ([`SPS-AUTH-017`](auth.md#SPS-AUTH-017)). MCP uses the
same pair ([`SPS-MCP-018`](../modules/mcp.md#SPS-MCP-018)).

<a id="SPS-GRANT-003"></a>
**`SPS-GRANT-003`** — The pod MUST stop counting a revoked grant from the caller's next request
on. This also holds for an access token issued before the grant was revoked.

Bob's application holds `notes#read`, and its token is valid for another hour. Alice revokes the
grant. On the next request, the application can no longer read `notes`. If it also holds
`notes#read**` from another grant, it still reads `notes` through that one.

## 2. Permissions

A grant names an anchor and a permission. The anchor is usually a context. This chapter writes a
grant as `<anchor>#<permission>` and shortens a context IRI to its path. So `notes#read` is `read`
on `{pod}/_system/contexts/notes`. How a pod stores grants is its own choice.

There are five permissions. For a grant anchored at the context `R`:

| Permission | Reads | Writes | Administers |
|---|---|---|---|
| `read` | `R` | — | — |
| `read**` | `R` and below | — | — |
| `write` | — | `R` | — |
| `write**` | — | `R` and below | — |
| `manage**` | — | — | `R` and below |

Each permission stands on its own. An application that reads and edits `notes` holds two grants,
`notes#read` and `notes#write`. A consent screen can offer both as one choice, "Read and edit". An
application that only submits data needs `write` alone. Writing includes replacing and deleting.

<a id="SPS-GRANT-005"></a>
**`SPS-GRANT-005`** — The pod MUST reject a grant unless its anchor is one of these:

- a canonical context IRI inside the pod's base URL;
- the pod's context namespace `{pod}/_system/contexts`, with the permission `read**` or `manage**`.

<a id="SPS-GRANT-006"></a>
**`SPS-GRANT-006`** — The pod MUST reject any permission other than `read`, `read**`, `write`,
`write**` and `manage**`.

| Grant | Valid? |
|---|---|
| `family#write**` | yes |
| `{pod}/_system/contexts#manage**` | yes: it administers every context of the pod |
| `{pod}/_system/contexts#read**` | yes: it reads every context of the pod |
| `{pod}/_system/contexts#write**` | no: the namespace takes only `read**` and `manage**` |
| `{pod}/_system/contexts#read` | no: the namespace is no context, so there is nothing to read at the anchor alone |
| `{pod}#manage**`, `{pod}/_system#manage**` | no: neither is a context or the context namespace |
| `family#manage`, `family#*` | no: neither is a permission |

## 3. Reach

`tasks#write` reaches `tasks`. `tasks#write**` also reaches `tasks/inbox`. Neither reaches
`tasks-private`.

<a id="SPS-GRANT-007"></a>
**`SPS-GRANT-007`** — The pod MUST give each permission the reach in the §2 table. "`R` and below"
means `R` and every context whose IRI starts with `R` followed by `/`. The pod MUST NOT treat a
context whose IRI only shares a prefix with `R` as below `R`. `read**` and `manage**` on the context
namespace MUST reach every context of the pod.

<a id="SPS-GRANT-033"></a>
**`SPS-GRANT-033`** — The pod MUST apply reach to a context IRI whether or not that context is
registered.

<a id="SPS-GRANT-008"></a>
**`SPS-GRANT-008`** — When the pod lists the contexts a grant reaches, it MUST list registered
contexts only.

| Grant | Situation | Outcome |
|---|---|---|
| `family#write**` | `family/trip` is created a year after the grant | the holder writes to `family/trip` |
| `family#manage**` | `family/trip` does not exist yet | the holder may create it |
| `family#manage**` | the pod lists what the grant reaches | `family/trip` appears only once it exists |

The read path, the write path and context management all use this one rule.

## 4. What a permission allows

A person with `family#manage**` can see who holds grants on `family`. To read private data there, the
same person also needs a grant such as `family#read**`. To change it, they need one such as
`family#write**`.

<a id="SPS-GRANT-009"></a>
**`SPS-GRANT-009`** — Within a grant's reach, the pod MUST allow exactly what the §2 table gives
its permission.

An application with only `inbox#write` can add a report to `inbox`. It gets no statements back from
`inbox`, through a read, a query or the answer to its own write.
[Writing without reading](lod-crud.md#writing-without-reading) shows what the answer to a write
still tells it.

Administration means:

- listing the grants anchored within reach, and who holds them;
- adding and withdrawing those grants ([`SPS-GRANT-034`](#SPS-GRANT-034),
  [`SPS-GRANT-036`](#SPS-GRANT-036));
- creating, changing and deleting contexts within reach, where the pod offers the
  [context-management module](../modules/context-management.md).

<a id="SPS-GRANT-034"></a>
**`SPS-GRANT-034`** — If the pod offers an interface to administer grants, it MUST let a caller
list, add and withdraw only grants whose anchor lies within the caller's `manage**` reach. `manage**`
on the context namespace also reaches grants anchored at the namespace.

<a id="SPS-GRANT-036"></a>
**`SPS-GRANT-036`** — The pod MUST NOT let a manager add to an application's delegation or widen
it. Only the person's consent can do that ([`SPS-GRANT-013`](#SPS-GRANT-013)). A manager can
withdraw a delegation whose anchor lies within its reach.

| Holder of | Request | Outcome |
|---|---|---|
| `family#manage**` | withdraw Bob's `family/kids#read**` | allowed |
| `family/kids#manage**` | withdraw a grant on `family` | refused: `family` is outside its reach |
| `family#manage**` | add `family/trip#write` for Carol | allowed |
| `{pod}/_system/contexts#manage**` | withdraw Dan's `{pod}/_system/contexts#read**` | allowed |
| `notes#read` | withdraw a grant on `notes` | refused: `read` administers nothing |
| `family#manage**` | add `family#write` to an application acting for Carol | refused: only Carol's consent widens it |

[Web Access Control](https://solid.github.io/web-access-control-spec/) has similar ideas. It uses
`acl:Control` for administration and `acl:default` for inheritance. In WAC, a child's own ACL
replaces the inherited one. In sempods, grants add up. A `read` grant on `family/trip` leaves
`family#write**` in effect there.

## 5. Who holds what

The owner can create the first context of an empty pod. An application acting for the owner still
receives only what the owner delegates to it.

<a id="SPS-GRANT-011"></a>
**`SPS-GRANT-011`** — The pod MUST allow its owner to read, write and administer every context of
the pod, registered or not. The pod MUST NOT require a stored grant for that.

So the owner passes the grant check for an absent context. The operation then follows its usual
rules for an absent target.

<a id="SPS-GRANT-012"></a>
**`SPS-GRANT-012`** — The pod MUST limit any other identity to the grants given to that identity
on that pod, and to public read (§7).

<a id="SPS-GRANT-013"></a>
**`SPS-GRANT-013`** — The pod MUST give an application what three things have in common: its
request, the person's approval at consent, and what the person **effectively holds**.

```
granted = requested ∩ approved ∩ person's effective permissions
```

<a id="SPS-GRANT-028"></a>
**`SPS-GRANT-028`** — The pod MUST intersect per permission and over reach, not over grant
strings. It MUST keep the result as grants with their reach, so that the result covers contexts
created later.

In these examples, the person approves the whole request unless the row says otherwise.

| The person holds | The application asks for | The person approves | The application receives |
|---|---|---|---|
| `notes#write`, `notes#read**` | `notes#read**`, `notes#write**` | all | `notes#read**`, `notes#write` |
| `notes#read**`, `notes#write**` | `notes#read**`, `notes#write**` | `notes#read` only | `notes#read` |
| `notes#write**` | `notes#read` | all | nothing: writing gives no reading |
| `notes#write**` | `notes/work#write` | all | `notes/work#write` |
| `family#manage**` | `{pod}/_system/contexts#manage**` | all | `family#manage**` |
| `family#manage**` | `family/kids#manage**` | all | `family/kids#manage**` |
| `family#manage**` | `family-archive#manage**` | all | nothing: a sibling with the same prefix |

An application can [name the grants](auth.md#asking-for-named-access) it asks for. It then keeps what
it already holds and receives the result in addition ([`SPS-AUTH-078`](auth.md#SPS-AUTH-078)). In an
ordinary consent, the result replaces what it holds ([`SPS-AUTH-077`](auth.md#SPS-AUTH-077)).

<a id="SPS-GRANT-030"></a>
**`SPS-GRANT-030`** — The pod MUST NOT require an application to be installed or pre-registered
before a person may delegate to it.

<a id="SPS-GRANT-035"></a>
**`SPS-GRANT-035`** — The pod MUST NOT require the person who delegates to be the pod owner.

<a id="SPS-GRANT-014"></a>
**`SPS-GRANT-014`** — When evaluating a delegation, the authorization server MUST answer
`consent_required` if the [intersection](#SPS-GRANT-013) gives no permission to read, write
or administer and the application receives no `public-read` scope.

Apply this test at consent and when reusing an earlier decision. A public context alone
gives a token no access. An approved `public-read` scope suffices even on an empty pod. So does
`{pod}/_system/contexts#manage**`, which lets the application create the first context on a
pod with context management. If the person refuses the whole request, the server returns
[`access_denied`](auth.md#SPS-AUTH-025).

## 6. Narrowing and widening

An application holds `notes#read**` and `notes#write**`. The person's access falls to `notes#read**`
and `notes#write`, so the application keeps those two. Later the person holds `notes#write**` again.
The application regains it only after a fresh consent.

<a id="SPS-GRANT-015"></a>
**`SPS-GRANT-015`** — When a person loses effective authority on a pod, the pod MUST recompute
every delegation that person authorized there. It MUST keep only the part the person still holds.

A person loses authority when a grant is withdrawn, when a context is deleted, or when the person
stops being the owner. A console the former owner delegated keeps only what the former owner's
explicit grants still give.

<a id="SPS-GRANT-017"></a>
**`SPS-GRANT-017`** — When a context is deleted, in whatever way, the pod MUST remove the grants
anchored at it, application delegations included. A context created later at the same IRI MUST NOT
bring them back.

<a id="SPS-GRANT-018"></a>
**`SPS-GRANT-018`** — If a person loses authority while a consent is in progress, the pod MUST apply
the loss to the delegation that consent creates. The authorization server MUST answer
`consent_required` if [`SPS-GRANT-014`](#SPS-GRANT-014) then applies to the result.

<a id="SPS-GRANT-019"></a>
**`SPS-GRANT-019`** — The pod MUST NOT enlarge an existing delegation when the person gains
authority. The person can enlarge it through a fresh consent.

## 7. `public-read`

Suppose `blog` is public and `notes` is private. A caller without any credential can read `blog`.
An application with `notes#read` and the `public-read` scope can read both.

<a id="SPS-GRANT-031"></a>
**`SPS-GRANT-031`** — The pod MUST let a caller without any credential read its public contexts, on
every read surface this specification defines. The pod MUST NOT require authentication for that.

<a id="SPS-GRANT-032"></a>
**`SPS-GRANT-032`** — The pod MUST give a caller without credentials read access to exactly its
public contexts.

<a id="SPS-GRANT-020"></a>
**`SPS-GRANT-020`** — `public-read` is a feature scope, not a grant. When an access token carries
it, the pod MUST add its currently public contexts to what the caller may read under its current
grants.

Alice can [approve `public-read`](auth.md#SPS-AUTH-042) while `blog` is private. With only
that scope, the same valid token gains read access when she publishes `blog` and loses it
when she makes `blog` private again. A separate `notes#read` grant keeps working throughout.

## 8. Enforcement

A write to `plan` in the context `family` has two targets. The pod limits the change to `family`.
It also checks that every statement in the request describes `plan`.

<a id="SPS-GRANT-023"></a>
**`SPS-GRANT-023`** — The pod MUST enforce grants on its server. It MUST NOT rely on a client to
limit its own requests. It MUST NOT trust a client's claim about which contexts a request should
touch.

<a id="SPS-GRANT-024"></a>
**`SPS-GRANT-024`** — The pod MUST NOT return statements from a context the caller may not read.

This holds for every response, so also for the answer to a write and for an error message.

<a id="SPS-GRANT-025"></a>
**`SPS-GRANT-025`** — On a write, the pod MUST change statements only in the target context.

<a id="SPS-GRANT-026"></a>
**`SPS-GRANT-026`** — The pod MUST reject a write whose body contains a statement about a subject
other than the target resource.

A write has one target context: the one it names, or the caller's default context
([`SPS-CRUD-007`](lod-crud.md#SPS-CRUD-007)). For a
well-formed direct HTTP write, the pod answers `401` for a missing or rejected token. It answers
`403` for a valid token without write authority on the target ([`SPS-CORE-014`](index.md#SPS-CORE-014),
[`SPS-CORE-015`](index.md#SPS-CORE-015), [`SPS-CORE-018`](index.md#SPS-CORE-018)). On a read, the
pod leaves out every context the caller cannot read. A resource with no visible statements then
answers `404`. A SPARQL or Find request with no visible matches succeeds with an empty result
([`SPS-CORE-017`](index.md#SPS-CORE-017)).
