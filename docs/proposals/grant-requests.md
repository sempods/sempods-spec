# Ask for access to named areas or the whole pod

**Proposed design. Non-normative.** [sempods-kotlin#610](https://github.com/sempods/sempods-kotlin/issues/610)
owns the design discussion. See the [initial review](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6460158049),
the [review of the proposed scope](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6461382360)
and the [review of grants across devices](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6476552289).
There is no adoption PR. The current [grants](../../spec/core/grants.md) and
[authorization](../../spec/core/auth.md) chapters still apply.

Alice wants to share the list she edits in Tasks. She also manages a family calendar.
The consent dialog calls each context an **area**. Tasks already knows which area holds
the list. It uses the full IRI of `apps/tasks` from the [catalogue](../../spec/core/contexts.md#SPS-CTX-034)
as its `identifier` and asks for `manage**`. Alice sees a request to administer the task area
and everything below it. The calendar stays out of the decision.

An owner console can [name the namespace](#the-whole-pod) to ask for every area, including
future ones. Both clients use the same optional [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396.html)
request format. An app that does not know its target can still use ordinary consent.

## Five permissions

| Action | One context | The context and all its descendants |
|---|---|---|
| Read data | `read` | `read**` |
| Write data | `write` | `write**` |
| Administer access and contexts | — | `manage**` |

Each action stands on its own. The suffix `**` belongs to the permission.
It extends the action to current and future descendants along
[path boundaries](../../spec/core/grants.md#SPS-GRANT-007).
For example, `family#read**` covers `family/trip` and skips `family-archive`.
Here `family` stands for `https://pods.example/alice/_system/contexts/family`.

### What the person approves

The usual choices are “Read” and “Read and edit”. The second gives both `read` and `write`.
Offer “Write only” when an app asks for it. Explain that writing can replace or delete data.
[Web Access Control](https://solidproject.org/TR/wac#access-modes) also separates `acl:Read`
and `acl:Write`. It has a distinct `acl:Append` mode for adding data.

A writer with no read access gets no statements from that area through reads, queries or write
responses. [Creation and precondition results](../../spec/core/lod-crud.md#SPS-CRUD-033)
and [individual changes](../../spec/core/lod-crud.md#SPS-CRUD-044) can still reveal whether
a resource or value existed. The [catalogue](../../spec/core/contexts.md#SPS-CTX-034) shows
the writer the registered context IRI and its writable flag. This needs a narrow exception
to [SPS-CORE-017](../../spec/core/index.md#SPS-CORE-017). The description remains visible
only to readers and managers.

A manager can give others access and withdraw grants. Where the
[context management module](../../spec/modules/context-management.md#SPS-CTX-019) is available,
a manager can also create, change and delete contexts. Administration alone gives no data access.
Explain which areas the app can share and whether changes need confirmation.
Grants the app gives others can outlast its connection.
See [SPS-AUTH-072](../../spec/core/auth.md#SPS-AUTH-072).

Administration always includes descendants. A manager of `family` can therefore see and withdraw
a grant such as `family#read**` in full. Keep the
[limits on managing grants](../../spec/core/grants.md#SPS-GRANT-034).
In the consent flow, only the person can
[widen an app's delegation](../../spec/core/grants.md#SPS-GRANT-036).
The pod rejects the old action name `manage` in new requests.

The namespace `{pod}/_system/contexts` accepts only `read**` and `manage**`.
A console that needs to read and administer every area asks for both permissions.
A namespace manager can also administer grants anchored at the namespace itself.
This proposal defers pod-wide writing until there is a concrete use case.

## Grants on all devices

The pod checks the [current grants of the app and person](../../spec/core/grants.md#SPS-GRANT-002)
on every request. Show this in both consent dialogs. For example, “This gives the app access
on all your devices until you withdraw it.” The lifetime choice applies to the connection.
The [grants](../../spec/core/grants.md#SPS-GRANT-038) can outlast it.

Alice lets a console read Notes on a borrowed computer. Later she approves administration
of Family on her phone. The console on the phone can now read Notes and administer Family.
The borrowed computer's old tokens can do neither.

If either dialog grants [additional administration](../../spec/core/grants.md#SPS-GRANT-028),
the pod ends all earlier connections for that app and person on this pod at approval.
It immediately rejects their access tokens, even before expiry, and revokes their
[refresh token families](../../spec/core/auth.md#SPS-AUTH-033). Tell the person before
approval that the app will need to sign in again elsewhere.

This includes granting `manage**` for the first time and extending it from Family to
the whole pod. Confirming Family again or approving a child it already covers leaves
other connections open. So does adding read or write access.

This is an exception to [keeping connections on other devices](https://github.com/sempods/sempods-spec/issues/142).
The [OpenID Grant Management draft](https://openid.net/specs/oauth-v2-grant-management-ID1.html)
also calls for invalidating existing refresh tokens on `merge` for confidential clients.
Immediate refusal of access tokens is a sempods choice.

The console can [sign in again](#when-to-ask-again) on Alice's laptop without another
approval. Ending an app connection leaves the pod session intact. On the borrowed
computer, an active pod session can still allow silent sign-in. Once that session
ends, Alice has to log in again.

## Request access to named areas

A pod can advertise the RFC 9396 type as soon as it supports named requests. The client looks for
`https://schema.sempods.org/authorization/context-access` in `authorization_details_types_supported`
in the pod's [authorization server metadata](../../spec/core/auth.md#SPS-AUTH-066).
See [RFC 9396 section 10](https://www.rfc-editor.org/rfc/rfc9396.html#section-10).
If the type is absent, an app that can work with ordinary consent can offer that flow.
A client that needs proof of a specific grant stops.

Send `authorization_details` as a JSON array encoded once as a form parameter at the
[authorization endpoint](../../spec/core/auth.md#SPS-AUTH-021). Each object has one target.
Its [actions](https://www.rfc-editor.org/rfc/rfc9396.html#section-2.2) apply only to that target.

| Request | What the person can decide |
|---|---|
| No `authorization_details` | Review, add or remove the app's grants in the ordinary editor, or disconnect the app. |
| One or more objects with `identifier` | Review existing grants separately. Approve, narrow or decline the requested additions in one dialog. The dialog offers no unrelated areas and creates none. |

Each object has three required fields.

- `type` is the advertised type.
- `identifier` is the full [canonical IRI](../../spec/core/contexts.md#SPS-CTX-002) of a context
  in this pod or the exact namespace IRI. Use one object per distinct target.
- `actions` is a nonempty array of distinct permissions valid for that target.

If any object lacks `identifier`, the pod rejects the entire request with
[`invalid_authorization_details`](https://www.rfc-editor.org/rfc/rfc9396.html#section-5).
The same error covers an empty array, a repeated target or a target on another pod.
It also covers unknown types, invalid actions and missing, unknown or repeated fields.
The error alone cannot tell a client which part failed.

Keep `scope` for features such as `public-read` and for the lifetime request `offline_access`.
A grant never appears there. An
[OAuth scope token](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.3) can only contain
ASCII. A context path can contain `grüße` and
[excludes percent encoding](../../spec/core/contexts.md#SPS-CTX-013).
A context IRI cannot change the
[OAuth resource or audience](https://www.rfc-editor.org/rfc/rfc9396.html#section-3.2).

### The whole pod

An owner console can ask to administer all areas with this `authorization_details` value.

```json
[
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "identifier": "https://pods.example/alice/_system/contexts",
    "actions": ["manage**"]
  }
]
```

Give namespace access its own decision, even within a larger request. Show who is asking
and what the app could do in every current and future area.
Keep the lifetime choice visible in every dialog.
[`offline_access`](../../spec/core/auth.md#SPS-AUTH-059) suggests the longer connection.
The person can choose either lifetime for this connection independently of the grants.

Bob administers only `family` on Alice's pod. He can approve that part of the request.
The console receives `family#manage**` and can open a view limited to Family.
For full administration it checks for `manage**` at the exact namespace in the token response.
This works even on an empty pod. Grants on every area registered today cannot establish that right.

### Several named areas

An app can ask to read Family and edit Notes in one dialog.

```json
[
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "identifier": "https://pods.example/alice/_system/contexts/family",
    "actions": ["read"]
  },
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "identifier": "https://pods.example/alice/_system/contexts/notes",
    "actions": ["read", "write"]
  }
]
```

Alice can approve reading Family and decline Notes. The pod evaluates the
[intersection](../../spec/core/grants.md#SPS-GRANT-013) of request, approval and the person's
effective rights for each action [over its reach](../../spec/core/grants.md#SPS-GRANT-028).
Even approving both objects adds no write access to Family.
Treat missing and inaccessible named contexts alike. Offer neither and disclose no reason.

### Consent and cancellation

Bind the request and the person's decision to the [session and single-use form](../../spec/core/auth.md#SPS-AUTH-026).
Recheck the person's [authority at submission](../../spec/core/grants.md#SPS-GRANT-018).

| Decision | Result |
|---|---|
| The person cancels or refuses the whole request | Return [`access_denied`](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.1.2.1). Issue no code and leave existing access unchanged. |
| The person approves part or all of the request and the app receives access | Preserve existing app grants. Add only the access the person approves and can delegate. Return a code. |
| The person approves but the result meets the [empty delegation conditions](../../spec/core/grants.md#SPS-GRANT-014) | Return `consent_required` without a code. |

Public visibility alone cannot satisfy a request for a durable read grant.
New grants take effect at approval. If the redirect is lost, the grants remain and any
[connections that ended](#grants-on-all-devices) stay closed.
[Refuse a code](../../spec/core/auth.md#SPS-AUTH-062) if a later decision superseded it.

Protect names in transit and keep them out of logs, referrers and callback URLs.
[Pushed authorization requests](https://www.rfc-editor.org/rfc/rfc9126.html) can keep them out
of the browser URL. See [RFC 9396 sections 12 and 13](https://www.rfc-editor.org/rfc/rfc9396.html#section-12).

### What the token response tells the app

For a connection that requested this type, return the grants it can use now in
`authorization_details` at code exchange and on every refresh. These are **all current
grants of the app for this person on this pod**. Group grants by anchor. A namespace
`read**` is one object even with 5,000 areas. Ordinary connections omit the field,
including after [refresh token rotation](../../spec/core/auth.md#SPS-AUTH-033).

Bob's console can already read Notes. It sends the [namespace request](#the-whole-pod)
without a `scope` parameter. Bob approves administration of Family. The console keeps
its access to Notes. It can administer Family alone.

```json
{
  "access_token": "illustrative-token",
  "token_type": "Bearer",
  "expires_in": 600,
  "authorization_details": [
    {
      "type": "https://schema.sempods.org/authorization/context-access",
      "identifier": "https://pods.example/alice/_system/contexts/family",
      "actions": ["manage**"]
    },
    {
      "type": "https://schema.sempods.org/authorization/context-access",
      "identifier": "https://pods.example/alice/_system/contexts/notes",
      "actions": ["read"]
    }
  ]
}
```

[RFC 9396 section 7](https://www.rfc-editor.org/rfc/rfc9396.html#section-7) ties the
answer to the issued access token. The authorization server makes the grants available
to the [resource server](https://www.rfc-editor.org/rfc/rfc9396.html#section-9).
Keep [grants out of the access token](../../spec/core/grants.md#SPS-GRANT-001).

The response describes access at issue time. If Bob later approves writing Notes
on another device, a valid token can use that grant on the next request.
A [withdrawal](../../spec/core/grants.md#SPS-GRANT-003) takes effect just as quickly.
A refresh can therefore report more or fewer grants than the first response.
[Additional administration](#grants-on-all-devices) ends the earlier connections.

These changes concern grants. [RFC 6749 section 6](https://www.rfc-editor.org/rfc/rfc6749.html#section-6)
restricts the scopes a client can request on refresh. Refresh may
[narrow feature scopes](../../spec/core/auth.md#SPS-AUTH-031) and stays bound to
[approved scopes and resource servers](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14.2).

A client normally omits details at the token endpoint. If it supplies them on exchange
or refresh, the original request must have used this type. Accept only targets equivalent
in action and reach to the app's current grants. Refuse a wider or narrower set with
[`invalid_authorization_details`](https://www.rfc-editor.org/rfc/rfc9396.html#section-6).

### When to ask again

Bob's console can ask just for Family the next time. It asks for the namespace again
only when Bob chooses to request broader access.

A returning `did:web:` client can skip the dialog when the app's grants cover the request,
even on a new device. Ask again for a named request if the person can approve access
the app still lacks. A request for less leaves existing grants in place.

For example, Bob repeats the namespace request on his laptop. If Family is all he can
delegate and the app already administers Family, he has no further decision to make.

Keep the [prompt rules](../../spec/core/auth.md#SPS-AUTH-039).

- `prompt=consent` always asks again. A [`dyn:` client](../../spec/core/auth.md#SPS-AUTH-010)
  keeps its dialog on every interactive request.
- [`prompt=none`](../../spec/core/auth.md#SPS-AUTH-040) shows no dialog. If login is needed,
  return `login_required`. If approval is needed, return `consent_required`. A silent
  sign-in never adds a grant.

## When the pod decides

A pod can let its policy decide which apps act with the person's current rights instead
of asking for individual consent. For example, Bob's organization installs a search app.
When Bob joins Team B, the app can search Team B's area immediately. A pod that uses
this model does not advertise the named request type. Apps use the
[catalogue](../../spec/core/contexts.md#SPS-CTX-034) to learn their access. This would require an exception to
[SPS-GRANT-019](../../spec/core/grants.md#SPS-GRANT-019).

## Compatibility and adoption

This proposal reopens two parts of the [decision under #156](manage-administration.md).
Writing becomes independent of reading. Administration keeps its reach and takes the name
`manage**`. Interpret stored grants by their source revision. Keep each anchor and preserve
withdrawals. An old reader could silently give a write-only app permission to read.

| Earlier permission | Proposed equivalent |
|---|---|
| `read` or `read**` | Unchanged |
| `write` | `read` and `write` |
| `write**` | `read**` and `write**` |
| `manage` as adopted under #156 | `manage**` |
| `manage` before #156 | `read**` and `write**`. The owner grants administration afresh under the [earlier migration decision](manage-administration.md#migration). |

Check all seven nonempty combinations of catalogue flags. The
[TypeScript decoder](https://github.com/sempods/sempods-typescript/issues/514) rejects the
whole catalogue for a write-only or management-only entry. Management alone is already valid.
Keep [client credentials](../../spec/core/auth.md#SPS-AUTH-032) outside this consent flow.
Existing MCP clients can keep requesting feature scopes. A
[tool call](../../spec/modules/mcp.md#SPS-MCP-018) uses the same grants as its HTTP equivalent.

Following the [vision](../vision.md#what-belongs-in-the-contract), pods need to agree on
the meaning of each permission. Adopt the permissions first. Named requests can follow
as an optional capability.

| Area for [normative adoption](../../GOVERNANCE.md#how-a-change-is-made) | What to review |
|---|---|
| [Grants](../../spec/core/grants.md#SPS-GRANT-005) | Review permissions, the namespace and intersection in SPS-GRANT-005 through 009, 013, 028 and 034. Keep SPS-GRANT-002 and 014 unchanged. |
| [Administration](#grants-on-all-devices) | Review [SPS-AUTH-033](../../spec/core/auth.md#SPS-AUTH-033), 061, 062 and 063 for ending earlier connections when administration expands. Cover outstanding access tokens as well as refresh tokens. |
| [Pod policy](#when-the-pod-decides) | Review [SPS-GRANT-019](../../spec/core/grants.md#SPS-GRANT-019) for apps acting with the person's current rights. Check the consent rules in SPS-GRANT-013 and 036. |
| [Contexts](../../spec/core/contexts.md#SPS-CTX-024) and [visibility](../../spec/core/index.md#SPS-CORE-017) | Review visibility for writers under SPS-CORE-017 and the catalogue and description rules in SPS-CTX-024, 033 and 034. |
| [Authorization](../../spec/core/auth.md#SPS-AUTH-021) | Discovery, RFC 9396, consent, prompts, exchange and refresh. Review SPS-AUTH-010, 021, 024, 025, 026, 029, 031, 039, 040, 066 and 072. |
| [CRUD](../../spec/core/lod-crud.md#SPS-CRUD-033) and [modules](../../spec/README.md) | Check write responses and read isolation. Keep deletion under SPS-CTX-019 as administration and update [invariant 3](../../AGENTS.md#non-negotiable-invariants) to name `manage**`. Test the same permissions on queries, media and MCP. |
| [Contract views](../../openapi/README.md) | Update affected schemas, vocabulary, examples, requirement index and downstream citations with the chapters. |

Before adoption, decide which write outcomes a caller can learn without read access.
The [protocol profile discussion](https://github.com/sempods/sempods-spec/issues/176) continues separately.

## Later work on the default context

A [simple app](https://github.com/sempods/sempods-spec/issues/68) could eventually omit
`identifier` to ask for access to its default context. The pod could remember the person's
choice for that app at consent and reuse it across sign-ins. How clients would discover
this extension remains open. The token response and the catalogue are both candidates
for telling the app which context is its default.

The following cases illustrate the open questions about choosing and changing the default.

- With [one area](../../spec/core/contexts.md#SPS-CTX-039), the dialog could preselect it
  and still let Alice create a private one where supported. Adding a second area should
  preserve the choice she already confirmed.
- Alice might want to add Family to Tasks and keep `apps/tasks` as its default. She might
  also want to change the default without withdrawing either grant.
- If Alice deletes the chosen area, writes should never silently move to another area,
  even if only one remains.

The current [write rule](../../spec/core/lod-crud.md#SPS-CRUD-007) stays in force.
An [unfiltered read](../../spec/core/lod-crud.md#SPS-CRUD-014) can include a task from Family.
Saving it without `?context=` can create a second version in `apps/tasks`, even when Family
is read-only. An app editing across areas can read with
[`include_contexts=true`](../../spec/core/lod-crud.md#SPS-CRUD-022) and name the source
IRI in `?context=` on the edit.
