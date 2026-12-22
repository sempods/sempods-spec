# Ask for access to named areas or the whole pod

**Proposed design. Non-normative.** [sempods-kotlin#610](https://github.com/sempods/sempods-kotlin/issues/610)
owns the design discussion. See the [initial review](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6460158049)
and the [review of the proposed scope](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6461382360).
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
Only the person can [widen an app's delegation](../../spec/core/grants.md#SPS-GRANT-036).
The pod rejects the old action name `manage` in new requests.

The namespace `{pod}/_system/contexts` accepts only `read**` and `manage**`.
A console that needs to read and administer every area asks for both permissions.
A namespace manager can also administer grants anchored at the namespace itself.
This proposal defers pod-wide writing until there is a concrete use case.

## What each connection can do

Alice uses the same console on two devices. On her laptop she allows it to read Notes.
On her phone she also wants to administer the whole pod. She chooses a short connection
for the phone. The laptop keeps its original access.

| Alice's decision or action | Laptop | Phone |
|---|---|---|
| Connect the laptop to read Notes | Read Notes | No connection |
| Connect the phone to read Notes and administer the pod | Read Notes | Read Notes and administer the pod |
| Refresh the laptop's token | Read Notes | Read Notes and administer the pod |
| Let the phone connection expire | Read Notes | No connection |

The pod keeps the [app's grants](../../spec/core/grants.md#SPS-GRANT-002) for a verified
client and person on this pod. This proposal adds a limit to each connection. A connection
covers the tokens issued for one authorization, including its refresh tokens and their
successors. The same device can have two connections.

In both ordinary consent and named requests, distinguish **What this app can already do**
from **What to allow on this connection**. Alice can let the console read Notes on a
borrowed computer even while another connection can administer the pod. Leaving administration
out of this selection changes nothing on her other connections. Withdrawing it from the
app is a separate decision that affects all of them.

### How the limit works

The person sets the limit when approving the connection. Each action covers at most the
[reach](../../spec/core/grants.md#SPS-GRANT-028) the person can delegate. The limit includes
an existing grant only if the person confirms it for this connection. A new approval
can add grants to the app. It cannot widen an earlier connection.

On every request the pod intersects the app's current grants with the connection's limit
by action and reach. These **effective grants** govern access to data, the catalogue and
administration.

For example, an app with `family#read**` can have a connection limited to `family/trip#read`.
Selecting Trip uses the existing grant. It creates no separate grant on Trip.
A connection approved for `family#read**` can also read a new child of Family while that
grant remains in force. [Public reading](../../spec/core/grants.md#SPS-GRANT-020) stays
separate and follows the feature scope on the token.

A [withdrawal](../../spec/core/grants.md#SPS-GRANT-003) takes effect on the next request.
Reduce each affected limit by the authority lost, even if the connection is idle.
Suppose Alice withdraws administration while her phone is still connected. She later
approves it on a new laptop connection. Her phone can still read Notes. It cannot
administer the pod again without fresh approval. The same rule covers a partial loss
of authority. When a [context is deleted](../../spec/core/grants.md#SPS-GRANT-017),
remove grants and entries in connection limits anchored there. A surviving parent
with recursive access still covers future children.

Expiry ends that connection. The app's [grants](../../spec/core/grants.md#SPS-GRANT-038)
remain until withdrawn or their anchor is deleted. The pod binds each token to the
connection, pod, client and person. If it cannot verify that binding and the limit,
it grants no access through the app's delegation. The pod chooses how to enforce
this and keeps [grants out of access tokens](../../spec/core/grants.md#SPS-GRANT-001).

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
| No `authorization_details` | Choose access for this connection. The ordinary editor also offers separate actions to withdraw grants from the app or disconnect it. |
| One or more objects with `identifier` | Approve, narrow or decline each request in one dialog. Limit the selection to the requested actions and their reach. The dialog creates no areas. |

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

Bind the request and the selection for this connection to the
[session and single-use form](../../spec/core/auth.md#SPS-AUTH-026). Recheck the person's
[authority at submission](../../spec/core/grants.md#SPS-GRANT-018). When testing for an
empty delegation, count only the grants this connection would receive.

| Decision | Result |
|---|---|
| The person cancels or refuses the whole request | Return [`access_denied`](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.1.2.1). Issue no code and leave existing access unchanged. |
| The person approves part or all of the request and the connection receives access | Preserve existing app grants. Add only the new access the person approves and can delegate. Return a code bound to the approved selection. |
| The person approves but the result meets the [empty delegation conditions](../../spec/core/grants.md#SPS-GRANT-014) | Return `consent_required` without a code. |

Public visibility alone cannot satisfy a request for a durable read grant.
New grants take effect at approval. Losing the redirect leaves those grants in place.
Earlier connections keep their limits. [Refuse a code](../../spec/core/auth.md#SPS-AUTH-062)
if a later decision superseded it.

Protect names in transit and keep them out of logs, referrers and callback URLs.
[Pushed authorization requests](https://www.rfc-editor.org/rfc/rfc9126.html) can keep them out
of the browser URL. See [RFC 9396 sections 12 and 13](https://www.rfc-editor.org/rfc/rfc9396.html#section-12).

### What the token response tells the app

For a connection that requested this type, return its **effective grants** in
`authorization_details` at code exchange and on every refresh. Group grants by anchor.
Keep recursive grants intact. A namespace `read**` is one object even with 5,000 areas.
Ordinary connections omit the field even when another connection uses this type.
Both flows enforce the same [connection limit](#how-the-limit-works).

Bob's console can already read Notes on his laptop. On his phone it sends the
[namespace request](#the-whole-pod) without a `scope` parameter. Bob approves
administration of Family. Only that grant applies to the phone connection.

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
    }
  ]
}
```

To read Notes on the phone as well, the console can include a second object for
`notes#read` in its authorization request. Bob can approve both. The laptop still
cannot administer Family.

[RFC 9396 section 7](https://www.rfc-editor.org/rfc/rfc9396.html#section-7) ties the
answer to the issued access token. The authorization server makes the effective grants
available to the [resource server](https://www.rfc-editor.org/rfc/rfc9396.html#section-9)
for enforcement. The answer describes access at issue time. A withdrawal can make it stale.

A client normally omits details at the token endpoint. If it supplies them on exchange
or refresh, the connection must use this type. Accept only targets equivalent in action
and reach to this connection's effective grants. Refuse a wider or narrower set with
[`invalid_authorization_details`](https://www.rfc-editor.org/rfc/rfc9396.html#section-6).
The client can ask for a smaller set when requesting authorization.

[Refresh token rotation](../../spec/core/auth.md#SPS-AUTH-033) preserves the connection,
its remaining limit and its lifetime. Refresh may [narrow feature scopes](../../spec/core/auth.md#SPS-AUTH-031).
It stays bound to [approved scopes and resource servers](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14.2).

### When to ask again

Bob's console can ask just for Family the next time. It asks for the namespace again
only when Bob chooses to request broader access.

Ask for approval for a new connection or for more access. For a returning `did:web:`
client, the pod can skip the dialog if it can verify which active connection the client
is continuing and no decision remains. Matching the client and person alone is insufficient.
Keep the remaining lifetime and limit. A named request needs a new decision if the
connection would give access outside the request or the person could approve more
of the request than the connection covers.

For example, Bob repeats the namespace request on his phone. If Family is all he can
delegate and that connection already covers it, he has no further decision to make.
His laptop connection still needs approval to administer Family.

Keep the [prompt rules](../../spec/core/auth.md#SPS-AUTH-039).

- `prompt=consent` always asks again. A [`dyn:` client](../../spec/core/auth.md#SPS-AUTH-010)
  keeps its dialog on every interactive request.
- [`prompt=none`](../../spec/core/auth.md#SPS-AUTH-040) shows no dialog. If login is needed,
  return `login_required`. If approval is needed, return `consent_required`. A silent
  sign-in never adds authority.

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
Existing MCP clients can keep requesting feature scopes. Apply the same limit to a
[tool call and its HTTP equivalent](../../spec/modules/mcp.md#SPS-MCP-018).

Following the [vision](../vision.md#what-belongs-in-the-contract), pods need to agree on
the meaning of each permission and the access a connection gives. Adopt the permissions
first. Apply connection limits to ordinary consent before offering named requests as an
optional capability. Older connections may need fresh approval if their limits are unknown.

| Area for [normative adoption](../../GOVERNANCE.md#how-a-change-is-made) | What to review |
|---|---|
| [Grants](../../spec/core/grants.md#SPS-GRANT-005) | Permissions, namespace, intersection and partial results in SPS-GRANT-005 through 009, 013, 014, 028 and 034. |
| [Connections](../../spec/core/grants.md#SPS-GRANT-002) | Limit the use of app grants on each connection. Review SPS-GRANT-002, 003, 015, 017, 018 and 038, SPS-AUTH-033, 062 and 063, and SPS-MCP-018. |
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
