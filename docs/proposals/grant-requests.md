# Ask for access to an app's default area, named areas or the whole pod

**Proposed design. Non-normative.** [sempods-kotlin#610](https://github.com/sempods/sempods-kotlin/issues/610)
owns the design discussion. See also the [review of this proposal](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6460158049).
There is no adoption PR. The current [grants](../../spec/core/grants.md) and
[authorization](../../spec/core/auth.md) chapters still apply.

Alice gives Tasks permission to read and edit her personal tasks. Later, Tasks asks to manage
access so Alice can share the list. Alice also manages a family calendar. Permission to share
that calendar would leave the task list private and give Tasks control of the wrong data.

The dialog calls a context an **area**. Tasks can ask for
[its default context](#the-apps-default-context) each time. A console can
[name the namespace](#the-whole-pod) to ask for every area, including future ones.
Both use one optional [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396.html) request format.
Apps can still connect without it.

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

## One optional request format

Look for `https://schema.sempods.org/authorization/context-access` in
`authorization_details_types_supported` in the pod's
[authorization server metadata](../../spec/core/auth.md#SPS-AUTH-066).
[RFC 9396 section 10](https://www.rfc-editor.org/rfc/rfc9396.html#section-10) supplies discovery.
If the type is absent, a client that needs this assurance stops. An app that can work
with ordinary consent can offer that flow separately.

Send `authorization_details` as a JSON array encoded once as a form parameter at the
[authorization endpoint](../../spec/core/auth.md#SPS-AUTH-021). Each object has one target.
Its [actions](https://www.rfc-editor.org/rfc/rfc9396.html#section-2.2) apply only to that target.

| Request | What the person can decide |
|---|---|
| No `authorization_details` | Review, add or remove grants in the ordinary editor. Choose the app's default area there too. |
| One object without `identifier` | Approve actions on the app's default area. Choose or create that area if needed. |
| One or more objects with `identifier` | Approve, narrow or decline each request. Offer only the requested reach. Create no areas. |

Use the advertised `type` and a nonempty array of distinct permissions in `actions`.
An `identifier` is the full [canonical IRI](../../spec/core/contexts.md#SPS-CTX-002) of a context
in this pod or the exact namespace IRI. Use one object per distinct identifier.
The only request fields are `type`, `actions` and the optional `identifier`.
Reject an empty array, mixed named and unnamed objects, repeated or foreign targets,
unknown types, invalid actions and unknown or repeated fields with
[`invalid_authorization_details`](https://www.rfc-editor.org/rfc/rfc9396.html#section-5).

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

Apply the [intersection](../../spec/core/grants.md#SPS-GRANT-013) of request, approval and
the person's effective rights to each action [over its reach](../../spec/core/grants.md#SPS-GRANT-028).
Alice can approve reading Family and decline Notes. No action crosses between objects.
The app checks the returned grants before enabling each feature.
Treat missing and inaccessible named contexts alike. Offer neither and disclose no reason.
If the app has no surviving or newly approved grant and no public context is available, return
[`consent_required`](../../spec/core/grants.md#SPS-GRANT-014).
Public visibility alone cannot satisfy a request for a durable read grant.

Show existing access separately. A request with details only adds approved grants.
Declining the request leaves existing access intact. Bind the choice to the
[session and single-use form](../../spec/core/auth.md#SPS-AUTH-026). Recheck the person's
[authority at submission](../../spec/core/grants.md#SPS-GRANT-018). Apply the additions
and any choice of default together at approval. Losing the redirect does not undo that decision.
[Refuse a code](../../spec/core/auth.md#SPS-AUTH-062) if a later decision superseded it.

Protect names in transit and keep them out of logs, referrers and callback URLs.
[Pushed authorization requests](https://www.rfc-editor.org/rfc/rfc9126.html) can keep them out
of the browser URL. See [RFC 9396 sections 12 and 13](https://www.rfc-editor.org/rfc/rfc9396.html#section-12).

### What the token response tells the app

For connections that requested this type, return **all current grants** of the verified client
and person on this pod at code exchange and every refresh. Group them by anchor in
`authorization_details`. Keep recursive grants intact. A namespace `read**` is one object even
with 5,000 areas. Recompute [`default_context`](#how-the-app-recognizes-its-default) each time,
including after named requests. Ordinary connections omit `authorization_details` even if another
device used this type. Keep that distinction through
[refresh token rotation](../../spec/core/auth.md#SPS-AUTH-033).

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

## The app's default context

Tasks can send the same request at every sign-in.

```json
[
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "actions": ["read", "write"]
  }
]
```

An omitted `identifier` means the default context for this verified client and person on this
pod. All actions refer to that one context. If there is no confirmed choice, Alice selects
an existing area or creates a private one where supported. The namespace is never a default.
On a pod with [one registered context](../../spec/core/contexts.md#SPS-CTX-039) the choice of
target is automatic. Alice still decides whether to give Tasks access.

Remember the confirmed default across sign-ins and devices, including when a second context
appears. A named request leaves the default alone. Alice can add other areas in the ordinary
editor. Show which area will receive writes without a target.

### How the app recognizes its default

Suppose Tasks already administers Family. Alice chooses `apps/tasks` for her tasks and approves
reading and writing. The token response now includes both areas.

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
      "identifier": "https://pods.example/alice/_system/contexts/apps/tasks",
      "actions": ["read", "write"],
      "default_context": "https://pods.example/alice/_system/contexts/apps/tasks"
    }
  ]
}
```

`default_context` is a response-only field of this type. It gives the canonical IRI of the
confirmed default. This is
[enrichment under RFC 9396 section 7.1](https://www.rfc-editor.org/rfc/rfc9396.html#section-7.1).
The field conveys no permission. To check a requested action, find a grant anywhere in the
response that covers that action at this IRI. Tasks can edit `apps/tasks`.
Its grant on Family gives it no authority to share `apps/tasks`.

Include the field once, on the closest grant anchor with an action that reaches the default.
Use the default itself if it has a direct grant. For example, another app has `family/tasks`
as its default and only `family#read**`. Its token response contains this single detail.

```json
{
  "type": "https://schema.sempods.org/authorization/context-access",
  "identifier": "https://pods.example/alice/_system/contexts/family",
  "actions": ["read**"],
  "default_context": "https://pods.example/alice/_system/contexts/family/tasks"
}
```

The grant stays anchored at `family`. Even if the same object also listed `write`,
that action alone would cover only `family`.

Omit `default_context` if the choice is missing, the context disappeared or no current grant
reaches it. The client discards any previous value. It never guesses from array order.
If Alice deletes `apps/tasks` and only Family remains, writes without a target fail until
she confirms a new choice. This case needs an exception to the sole-context rule.
Losing access never moves the app's grants to another area.

### When to ask again

- For an unnamed request by a returning `did:web:` client, reuse the confirmed default
  while a grant still reaches it. Skip the dialog if no other choice is needed, even when
  Alice approved fewer actions than requested.
  To ask for more, Tasks sends `"actions": ["manage**"]` without `identifier` and adds
  `prompt=consent`. Alice sees `apps/tasks`.
- For named targets, ask again if the person can approve requested access that the app
  still lacks. If Bob has already delegated all of Family, asking him for the namespace
  again would give him no further choice.
- [`prompt=consent`](../../spec/core/auth.md#SPS-AUTH-039) always asks again.
  [`dyn:` clients](../../spec/core/auth.md#SPS-AUTH-010) keep their interactive dialog.
  With [`prompt=none`](../../spec/core/auth.md#SPS-AUTH-040), return `login_required`
  if login is needed or `consent_required` if a decision is needed. A silent sign-in
  never adds authority.

### Where edits go

A [write without `?context=`](../../spec/core/lod-crud.md#SPS-CRUD-007) goes to the default.
Without a valid target or write permission there, an otherwise valid authenticated write
gets [`403`](../../spec/core/index.md#SPS-CORE-018).
An [unfiltered read](../../spec/core/lod-crud.md#SPS-CRUD-014) combines all readable areas.

If Alice also lets Tasks read Family, Tasks can see a task from Family. Saving it with a
`PUT` that omits `?context=` can create a second version in `apps/tasks`. The original stays
in Family. This can happen even when Family is read-only. An app that edits across areas
reads with [`include_contexts=true`](../../spec/core/lod-crud.md#SPS-CRUD-022) and supplies
the source IRI in `?context=` on the edit.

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

Following the [vision](../vision.md#what-belongs-in-the-contract), the permission meanings
and write destination need agreement across pods. The request type is optional.
Implementations can introduce the permissions first, then named requests, then the stable
default. Advertise this type only once both named and unnamed requests work.
Discovery of a single type cannot distinguish those stages.

| Area for [normative adoption](../../GOVERNANCE.md#how-a-change-is-made) | What to review |
|---|---|
| [Grants](../../spec/core/grants.md#SPS-GRANT-005) | Permissions, namespace, intersection and partial results in SPS-GRANT-005 through 009, 013, 014, 028 and 034. |
| [Contexts](../../spec/core/contexts.md#SPS-CTX-024) and [visibility](../../spec/core/index.md#SPS-CORE-017) | Catalogue visibility for writers, default disclosure and stability in SPS-CORE-017 and SPS-CTX-024, 033, 034 and 039. Revisit the sole-context rule if the confirmed default disappears. |
| [Authorization](../../spec/core/auth.md#SPS-AUTH-021) | Discovery, RFC 9396, consent, prompts, exchange and refresh. Review SPS-AUTH-010, 021, 024, 026, 029, 031, 039, 040, 062, 066 and 072. |
| [CRUD](../../spec/core/lod-crud.md#SPS-CRUD-007) and [modules](../../spec/README.md) | Check write destinations and read isolation. Keep deletion under SPS-CTX-019 as administration and update [invariant 3](../../AGENTS.md#non-negotiable-invariants) to name `manage**`. Test the same permissions on queries, media and MCP. |
| [Contract views](../../openapi/README.md) | Update affected schemas, vocabulary, examples, requirement index and downstream citations with the chapters. |

### Questions for adoption

- When the person has declined a named grant, how can the app avoid asking at every sign-in?
- Which write outcomes can a caller learn without read access?

The related [data access](https://github.com/sempods/sempods-spec/issues/68) and
[protocol profile](https://github.com/sempods/sempods-spec/issues/176) discussions continue separately.
