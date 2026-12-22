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
| No `authorization_details` | Review, add or remove grants in the ordinary editor. |
| One or more objects with `identifier` | Approve, narrow or decline each request in one dialog. Only the requested areas are available. The dialog creates no areas. |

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

An owner console can send `scope=offline_access` alongside this `authorization_details` value.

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
The person can choose either lifetime independently of the grants.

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

Show existing access separately. Bind the decision to the
[session and single-use form](../../spec/core/auth.md#SPS-AUTH-026). Recheck the person's
[authority at submission](../../spec/core/grants.md#SPS-GRANT-018).

| Decision | Result |
|---|---|
| The person cancels or refuses the whole request | Return [`access_denied`](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.1.2.1). Issue no code and leave existing access unchanged. |
| The person approves part or all of the request and the app receives access | Keep existing grants and add only the approved grants within the person's reach. Return a code. The token response shows the resulting grants. |
| The person approves but the result meets the [empty delegation conditions](../../spec/core/grants.md#SPS-GRANT-014) | Return `consent_required` without a code. |

Public visibility alone cannot satisfy a request for a durable read grant.
Additions take effect at approval. Losing the redirect does not undo that decision.
[Refuse a code](../../spec/core/auth.md#SPS-AUTH-062) if a later decision superseded it.

Protect names in transit and keep them out of logs, referrers and callback URLs.
[Pushed authorization requests](https://www.rfc-editor.org/rfc/rfc9126.html) can keep them out
of the browser URL. See [RFC 9396 sections 12 and 13](https://www.rfc-editor.org/rfc/rfc9396.html#section-12).

### What the token response tells the app

For connections that requested this type, return **all current grants** of the verified client
and person on this pod at code exchange and every refresh. Group them by anchor in
`authorization_details`. Keep recursive grants intact. A namespace `read**` is one object even
with 5,000 areas. Ordinary connections omit `authorization_details` even if another device
used this type. Keep that distinction through [refresh token rotation](../../spec/core/auth.md#SPS-AUTH-033).

Suppose Bob's console could already read Notes. He approves administration of Family in
response to the [namespace request](#the-whole-pod) and chooses a short connection.
The console receives both grants. It can administer Family and cannot administer Notes.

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

The pod applies [the pair's current grants](../../spec/core/grants.md#SPS-GRANT-002) on every
request. The answer describes them at issue time. An older valid token on another device can
use a new grant immediately. A withdrawal takes effect on the
[next request](../../spec/core/grants.md#SPS-GRANT-003).
Tell the person about that effect before approval. A cached answer can be stale in either direction.

[RFC 9396 section 11.2](https://www.rfc-editor.org/rfc/rfc9396.html#section-11.2) discusses merging
existing and requested access. The live behavior is a sempods choice. The authorization server
[reports the assignment to the client](https://www.rfc-editor.org/rfc/rfc9396.html#section-7).
It makes the current grants available to the
[resource server](https://www.rfc-editor.org/rfc/rfc9396.html#section-9) for enforcement.
Keep [grants out of the access token](../../spec/core/grants.md#SPS-GRANT-001).

A client normally omits details at the token endpoint. If it supplies them on exchange or
refresh, the flow must already use this type. Accept only explicit targets equivalent to the
current grants in action and reach. Refuse a wider or narrower set with
[`invalid_authorization_details`](https://www.rfc-editor.org/rfc/rfc9396.html#section-6).
For example, an app that already writes Notes can ask to add reading Family at authorization.
It cannot obtain a token limited to reading Family. Refresh can still
[narrow feature scopes](../../spec/core/auth.md#SPS-AUTH-031) and stays bound to
[approved scopes and resource servers](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14.2).

### When to ask again

At the next sign-in, an app can request just the part of its original request that it
received and still needs. For example, Bob's console asks for `manage**` on Family's IRI.
It asks for the namespace again only when Bob chooses to request broader access.

For a returning `did:web:` client, the pod can skip the dialog when the person has no
further decision to make. Ask again if the person can approve requested access that the
app still lacks. Even if the console repeats its namespace request, Bob has already
delegated everything he can administer.

Keep the existing [prompt rules](../../spec/core/auth.md#SPS-AUTH-039).

- `prompt=consent` always asks again. A [`dyn:` client](../../spec/core/auth.md#SPS-AUTH-010)
  keeps its dialog on every interactive request.
- [`prompt=none`](../../spec/core/auth.md#SPS-AUTH-040) shows no dialog. If login is needed,
  return `login_required`. If a decision is needed, return `consent_required`. A silent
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
Existing MCP clients can keep requesting feature scopes.

Following the [vision](../vision.md#what-belongs-in-the-contract), pods need to agree on
the meaning of each permission. Adopt the permissions first. Named requests can follow as
an optional capability. Each step is useful on its own.

| Area for [normative adoption](../../GOVERNANCE.md#how-a-change-is-made) | What to review |
|---|---|
| [Grants](../../spec/core/grants.md#SPS-GRANT-005) | Permissions, namespace, intersection and partial results in SPS-GRANT-005 through 009, 013, 014, 028 and 034. |
| [Contexts](../../spec/core/contexts.md#SPS-CTX-024) and [visibility](../../spec/core/index.md#SPS-CORE-017) | Review visibility for writers under SPS-CORE-017 and the catalogue and description rules in SPS-CTX-024, 033 and 034. |
| [Authorization](../../spec/core/auth.md#SPS-AUTH-021) | Discovery, RFC 9396, consent, prompts, exchange and refresh. Review SPS-AUTH-010, 021, 024, 025, 026, 029, 031, 039, 040, 062, 066 and 072. |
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
