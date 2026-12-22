# Ask for access to one area, several areas or the whole pod

**Proposed design. Non-normative.** The current [grants](../../spec/core/grants.md)
and [authorization](../../spec/core/auth.md) chapters still apply.

The owning design discussion is [sempods-kotlin#610](https://github.com/sempods/sempods-kotlin/issues/610).
[Spec #68](https://github.com/sempods/sempods-spec/issues/68) covers ordinary data access.
[Spec #176](https://github.com/sempods/sempods-spec/issues/176) covers the related protocol profiles.
No adoption PR exists for this proposal. It reopens parts of the
[earlier administration decision](manage-administration.md). It does not change those issues' scope.

Use [one simple request](#a-small-request-without-rich-authorization-requests) for a task
editor or an owner console. Use [rich requests](#optional-rich-requests-for-named-or-multiple-targets)
to identify particular areas. See [migration](#existing-clients-and-migration) for existing clients
and [open decisions](#what-adoption-would-have-to-settle) for the adoption boundary.

## Start with a task list

Alice connects Tasks to her pod. Tasks asks to read and write in the same place.
Alice chooses an existing area called Personal or creates a private one.
The pod can put new tasks there. Tasks can get started without building a context IRI.

Later, Tasks wants to manage access to Personal. Alice also manages a different area called
Shared. Giving Tasks management of Shared would leave the feature broken and expose the wrong area.
The second request needs to identify Personal. Even a successful login proves nothing about that choice.

A console has a different need. It needs to administer every area, including areas created tomorrow.
An empty pod and a pod where Alice manages only Personal make good tests. The console needs a
positive answer about pod-wide authority even on an empty pod. Authority over Personal alone
can never satisfy that request.

This proposal separates three questions.

1. **What can the app do?** Read, write and administer are independent actions.
2. **Where?** The person selects a target, or the client names one. Recursion changes the reach
   of an action from that target.
3. **Which credentials can use it?** Ordinary connections use the app's current delegation.
   The [optional rich request](#two-ways-to-bind-a-rich-request) raises a separate question.

An area is the user-facing name for a context. The namespace is the root of all context paths.
It contains no statements of its own. This document shortens
`https://pods.example/alice/_system/contexts/apps/tasks` to `apps/tasks` in prose.

## Six permissions

Each row gives exactly one kind of authority. The plain form reaches the named context.
The recursive form reaches that context and all its descendants, including future ones.

| Action | One context | Context and descendants | What it permits |
|---|---|---|---|
| Read | `read` | `read**` | Read data, including through queries |
| Write | `write` | `write**` | Create, replace, change and delete data |
| Administer | `manage` | `manage**` | Manage grants and, where offered, the lifecycle of contexts |

A task editor usually needs `read write`. A collector can request `write` alone.
Write access can destroy data. A service that should only append events needs a different guarantee.
A manager can give another person access. It can also make a context public or delete it
where the [lifecycle module](../../spec/modules/context-management.md#SPS-CTX-019) allows that.
The permission itself conveys no data read or data write. Changes a manager makes can outlast
the manager's own authority.

Keep [slash-bounded reach](../../spec/core/grants.md#SPS-GRANT-007).
`family#read**` reaches `family/trip` and skips `family-archive`.
The two stars are part of the permission name. The pod never expands them into a list of today's
contexts. A flat grant and a recursive grant remain distinct even on a pod with one context.

The namespace accepts the three recursive forms only. The table uses shorthand for a request.
The resulting anchor is always the namespace of the selected pod.

| Request | What the person approves |
|---|---|
| `contexts#read**` | Read every current and future area, including private areas |
| `contexts#write**` | Write in all those areas, including replacing or deleting data |
| `contexts#manage**` | Administer all those areas and grants at the namespace itself |

These operations confer no host administration or ownership. A console that needs to read
the data too asks for both `contexts#manage**` and `contexts#read**`.
An unqualified `manage**` always starts below the namespace.

### Limit changes to grants by their whole reach

Suppose Bob holds `family#manage`. He can give Carol `family#read`.
He cannot give her `family#read**` or `family/trip#write`. Nor can he withdraw a recursive
grant at `family`. Checking only the grant's anchor would allow all three mistakes.
A grant that reaches beyond Bob's authority stays outside his grant management view.
He cannot use replacement of a person's direct grants to remove it indirectly.

Bob can administer the existing context itself. He cannot create `family/trip`.
That requires management reaching the new path. Deleting `family` currently removes grants
anchored there. Refuse that deletion if it would also withdraw grants outside Bob's reach.
Keep the rule that only the authorizing person can widen an app's delegation.
A pod can still ask for [approval of one change](../../spec/core/auth.md#SPS-AUTH-070).

### Specify the effects of write without read

An app with only `tasks#write` can submit a write to Tasks. Its GET, HEAD, Find and SPARQL
results contain no data from Tasks. A write response never returns the prior contents.
Existing [conditional writes](../../spec/core/lod-crud.md#SPS-CRUD-034), creation status codes
and [edge outcomes](../../spec/core/lod-crud.md#SPS-CRUD-044) can reveal whether a resource or
a value existed. Write alone cannot promise secrecy about those facts. The consent needs to
distinguish writing from a blind drop box.

A writer needs to be able to address its target. The proposal would permit the catalogue to
show that registered target and its writable flag. Context descriptions would remain limited
to readers and managers. The [current visibility rule](../../spec/core/index.md#SPS-CORE-017)
needs an explicit, narrow catalogue exception for writers. A caller with none of the three
actions still learns nothing about a hidden context.

## Let the person choose an area

A request without a target binds all its actions to the **same selection**. For `read write`,
read on Personal plus write on Shared is insufficient. A broader existing grant can satisfy an
action if it covers the selected target. It stays as it was. A request can never infer a wider
grant from the fact that the app currently sees every registered context.

| What the app needs | What happens on a small pod | What happens on a large pod |
|---|---|---|
| One area without naming it | Explain the reach of the sole area and offer yes or no | Choose an area or create a private one where supported |
| Several areas | Use the one available if it meets the request | Select several eligible areas and retain their identities |
| A known area | Check that exact target | Check that exact target |
| All areas | Check authority at the namespace, even with one area | Check authority at the namespace, even with thousands |

If the only area also contains contacts, a grant there includes contacts.
Label the reach honestly. A pod that cannot isolate tasks can refuse the request.
A private area requires an explicit creation choice and permission to create it.
A pod without a lifecycle API can use an area already provisioned elsewhere.
An empty pod with no suitable area cannot satisfy a data request by granting the namespace.

### New and existing tasks

A client that never names a context can start with one area. When the person chooses a
single writable area for that purpose, the pod makes it the caller's
[write destination](../../spec/core/contexts.md#SPS-CTX-039).
This choice grants nothing. When a client asks a person to choose one or more areas for
writing, confirm the destination within the selection. Show a proposed change to an existing
destination and which connections it affects. An explicit request for a particular context
leaves the destination alone. A write without a context parameter needs a valid destination
and authority there. Otherwise it fails under [the write rule](../../spec/core/lod-crud.md#SPS-CRUD-007).

Reads without a filter still combine [all readable statements](../../spec/core/lod-crud.md#SPS-CRUD-014).
Old grants or public access can add data even if the person picked just one area this time.
A client editing one area can use a filter. A client with no context support can safely edit a
merged result only if it knows it came from its write destination.

For several areas the person can choose one destination for **new** tasks. An SDK can also
let the person pick a destination at creation. It keeps the pod, source context and subject
together for existing tasks. Grouped reads such as
[`include_contexts=true`](../../spec/core/lod-crud.md#SPS-CRUD-022) provide that evidence.
An edit goes to the source even if the destination for new tasks changed. If two areas describe
one subject, choose the source before editing or managing it. Never guess from the subject IRI.
Losing access or deleting an area cannot move grants, pending edits or approvals to another area.

A plain HTTP client can use the following sequence for one area.

| User action | Request | Condition |
|---|---|---|
| Connect | Authorize with `requested_grants=read write` | Alice chooses Personal and confirms the destination. |
| Create | `PUT /alice/tasks/7` without `?context=` and with `If-None-Match: *` | The pod writes only in Personal. |
| Show | `GET /alice/tasks/7` | The result includes every readable source for that subject. |
| Edit | `PUT /alice/tasks/7` with an applicable precondition | The client has established that the representation came from the write destination. |

An SDK can bind a task editor to the identifier in the selection result. The app can call
`save(task)` without constructing a context path. The SDK can still use `?context=` on the
wire. A client with no source information cannot safely update arbitrary tasks from a combined
list. If the destination can change between reading and writing, bind the edit to an explicit
target or ask for a new selection first.

A later request for Personal uses its exact identifier. A fresh request for `manage` with no
identifier asks the person to choose. It cannot certify authority over a previous selection.
A client without a reliable identifier or an exact request mechanism can open the pod's
management interface. Invitation flows and a new permission to invite are outside this proposal.

## Consent and ordinary connections

Keep the existing editor for clients that send no grant request. The person may review, add or
remove grants there. [Spec #121](https://github.com/sempods/sempods-spec/issues/121) covers
replacement in that editor. A request for specific new access only **adds** approved grants. Show what
the app already holds separately. Declining a request leaves previous grants and connections intact.

The pod evaluates the [intersection](../../spec/core/grants.md#SPS-GRANT-013) of the request,
approval and the person's effective rights for each action and its reach. A new request succeeds only when the result together with existing live authority covers
every requested action at its required reach. Public visibility alone cannot satisfy a durable
read request.
An incomplete result saves no new grants. This is a proposed additional condition on success.

| Situation | Outcome |
|---|---|
| Alice already granted `tasks#read**` and Tasks asks to read `tasks/today` | Satisfied. Keep the recursive grant. |
| Alice has `family#manage**` and the console needs `contexts#manage**` | No full approval. Do not silently delegate `family`. |
| Alice manages all registered areas through separate grants | No namespace approval, even when the catalogue lists no other areas. |
| Alice grants full management and later loses it | The console leaves full management mode. Recompute surviving rights. Partial access can continue only as such. |
| Alice later regains the missing authority | The lost part requires fresh consent. |

The distinction is observable. [Today's intersection example](../../spec/core/grants.md#SPS-GRANT-028)
permits a smaller subtree in answer to a namespace request. Keep the calculation for ordinary
narrowing. A console needs a separate guarantee of completeness.

Ask for namespace administration in a separate, deliberate step. Show the app or service,
its verified identity, the reach of each action and whether future changes need confirmation.
Keep unrelated data controls out of that decision. An exact request for one area shows only
that area. Existing rights stay visible. Public reading remains a separate choice.
`offline_access` concerns connection lifetime. It grants no data access.

Ordinary connections keep [the current pair rule](../../spec/core/grants.md#SPS-GRANT-002).
Within a pod the verified client and subject share one live delegation. A second device using
the same pair may immediately benefit from Alice's approval, even with an older token.
Revocation applies on the next request. Show this effect before the person adds authority.
An SDK uses its remembered area to address data. Only the server enforces access.

### When the change takes effect

In this proposal the pod saves the confirmed selection when the person approves it. At that point the pod
checks that the decision still matches the displayed grants, destination, client and authority.
Save the approved additions and any destination choice together. On a conflict, ask again before
applying either change. Record which decision the authorization code refers to.

An older ordinary connection can now use the addition. This remains true if the browser closes,
the redirect fails or the code expires. Tell the person when access becomes active and where to
review or withdraw it. The client can report an unconfirmed connection. It cannot infer that the
person declined. A later exchange cannot restore a superseded decision or undo a newer consent.
Waiting until exchange would avoid activating an abandoned flow. It would also defer an action
that the person already confirmed for the whole app. This choice needs review.

## A small request without Rich Authorization Requests

The examples below are **candidate protocol fields**. They let a small client test the design.
No pod or SDK is assumed to implement them. See the [vision](../vision.md#what-belongs-in-the-contract)
for the test a new field needs to pass.

OAuth defines [scope](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.3) as the scope of
the access request and the issued token. A client asking to add reading can already hold write
authority elsewhere. Calling its resulting credential read-only would mislead the client.
Keep `scope` for feature scopes and the independent lifetime request.
Per-context grants stay outside the access token under
[`SPS-AUTH-029`](../../spec/core/auth.md#SPS-AUTH-029).

Consider one optional [authorization parameter](https://www.rfc-editor.org/rfc/rfc6749.html#section-8.2)
named `requested_grants`. A value is a space-separated list of distinct actions for one
user-selected context, or a list of distinct namespace requests. Use one form per request.
The short form deliberately excludes paths such as `contexts/family#read`. Their canonical
IRIs belong in the rich request. This avoids parsing path aliases in a second grammar.
The table shows decoded fields. Form encoding turns `#` into `%23` and spaces into `+`.

| Decoded input at the authorization endpoint | Meaning |
|---|---|
| Neither grant parameter | Existing consent editor and existing scope behavior |
| `requested_grants=read write` | Choose one area for both actions |
| `requested_grants=read** write` | Read the selected subtree and write at its top |
| `requested_grants=contexts#manage**` | Require administration of the entire namespace |
| `requested_grants=read contexts#manage**` | Invalid mix of targets |

A candidate version marker in the issuer's [metadata](https://www.rfc-editor.org/rfc/rfc8414.html)
is `"sempods_grant_requests_supported": ["1"]`. Only use this form when advertised.
Leave it out of `scopes_supported`. Do not mix it with `authorization_details`.
A normal authorization code request keeps its client, redirect, state, PKCE and resource
parameters. Only the access-related fields appear below.

```text
requested_grants=read+write
```

Alice selects Personal. The redirect carries the code and the usual state.
At code exchange, the client receives a positive result for this transaction.

```json
{
  "access_token": "illustrative-token",
  "token_type": "Bearer",
  "expires_in": 600,
  "granted_access": [
    {
      "identifier": "https://pods.example/alice/_system/contexts/apps/tasks",
      "actions": ["read", "write"]
    }
  ]
}
```

The proposed `granted_access` response field describes the confirmed selection, including
requested actions already held. It reveals no unrelated grants. The issuer binds it to the code
and rechecks the decision at exchange. Its contents convey no continuing authority.
Refresh does not repeat the selection or create new grants.
The console can make the following request without knowing a context IRI or supporting RFC 9396.

```text
requested_grants=contexts%23manage**&scope=offline_access
```

For the console the matching result has the namespace as its identifier and `["manage**"]`
as its actions. Whether a refresh token was issued is a separate result.
An unknown request parameter can be ignored under
[RFC 6749 section 3.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.1).
Treat a missing, mismatched or incomplete confirmation as failure to establish the requested mode.
That failure cannot roll back changes made through a legacy editor on an older pod.
A client never infers it from a successful code exchange, a refresh token or the catalogue count.

### Check full access after login

Use the existing authenticated [context catalogue](../../spec/core/contexts.md#SPS-CTX-021)
for a current check. Consider a new RDF predicate `sps:namespacePermission` on the collection.
For example, the following Turtle excerpt shows the proposed assertion.

```turtle
<https://pods.example/alice/_system/contexts>
    <https://schema.sempods.org/namespacePermission> "manage**" .
```

Report each recursive permission currently effective at the namespace for this credential.
Never derive it by counting contexts. This assertion works with an empty catalogue. It adds
no fictitious named graph. An absent assertion supplies no proof, including on an older pod.

Before entering full mode, check both the transaction result and a fresh catalogue.
Check the catalogue again on restart, refresh, re-entry and after a permission failure or
change. Leave full mode if proof is missing. Do not retry an uncertain change automatically.
Every operation still checks live authority. A catalogue is a snapshot.
A separate privileged inspection endpoint would add a second discovery and permission surface.

This extension costs a discovery marker, a request field and a result field. A smaller alternative
is to keep the current editor and require rich requests for every exact target. That makes a
console depend on rich requests and leaves simple clients without a positive result. Another
alternative is a real OAuth action scope enforced on every token. That changes the ordinary
connection model. The candidate names and the need for a separate short form remain reviewable.
Public standardization also needs a decision on parameter and metadata registration.

## Optional rich requests for named or multiple targets

[RFC 9396](https://www.rfc-editor.org/rfc/rfc9396.html) defines `authorization_details`.
Its [common fields](https://www.rfc-editor.org/rfc/rfc9396.html#section-2.2) already express
actions and a resource identifier. Use one object per target. Combining lists of locations and
actions in one object would request every combination. That could turn reading Family and
writing Personal into writing Family as well.

The following type URI illustrates the syntax. Neither of the
[two binding variants](#two-ways-to-bind-a-rich-request) is selected. Publish a stable type
only after settling its meaning. Different meanings need distinct type identifiers.
Discover the exact type in [authorization server metadata](https://www.rfc-editor.org/rfc/rfc9396.html#section-10).

```json
{
  "authorization_details_types_supported": [
    "https://schema.sempods.org/authorization/context-access"
  ]
}
```

### Objects and combinations

- `type` is the advertised string. `actions` is a non-empty array of distinct permission names.
  An action has the same meaning in every object. The three fields described here form
  the complete first version of each object. Reject unknown or duplicate members.
- `identifier` is one full canonical context IRI returned by this pod or supplied by a trusted
  handoff. The namespace IRI is valid only for recursive actions. Validate the selected pod,
  the namespace boundary and the [canonical path](../../spec/core/contexts.md#SPS-CTX-002).
  Compare validated strings exactly. A prefix match against another tenant is insufficient.
- For a person selecting several areas, send a single object without `identifier`.
  Select at least one area. Every selected area receives the same requested actions. The response expands the selection
  to one object per concrete target. This follows the
  [enrichment pattern](https://www.rfc-editor.org/rfc/rfc9396.html#section-7).
  An unnamed target never resolves to the namespace.
- For named targets, use distinct identifiers. Reject a mix of named and unnamed objects.
  This draft requires all named objects together. If Alice declines one, the pod saves
  none of that request. Clients that can use optional targets can ask separately.
- A client can request an independent feature or lifetime in `scope`.
  Present the combined decision under [section 3.1](https://www.rfc-editor.org/rfc/rfc9396.html#section-3.1).
  The OAuth `resource` parameter continues to identify the intended resource server.
  A context IRI cannot change the audience.

Suppose a task app works in Personal. An invitation tells it the exact IRI of Family.
It needs read access to Family and local administration of Personal. The app passes the
following JSON array as the value of `authorization_details`, form-encoded once. For example,
the encoded field starts with `authorization_details=%5B%7B%22type%22%3A` after removing JSON
whitespace. An optional `scope=offline_access` is a separate form field.

```json
[
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "identifier": "https://pods.example/alice/_system/contexts/family",
    "actions": ["read"]
  },
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "identifier": "https://pods.example/alice/_system/contexts/apps/tasks",
    "actions": ["manage"]
  }
]
```

The person approves both targets. The example assumes no other data grants.
The authorization response remains a normal redirect. Here is one possible **token response**.

```json
{
  "access_token": "illustrative-token",
  "token_type": "Bearer",
  "expires_in": 600,
  "authorization_details": [
    {
      "type": "https://schema.sempods.org/authorization/context-access",
      "identifier": "https://pods.example/alice/_system/contexts/family",
      "actions": ["read"]
    },
    {
      "type": "https://schema.sempods.org/authorization/context-access",
      "identifier": "https://pods.example/alice/_system/contexts/apps/tasks",
      "actions": ["manage"]
    }
  ]
}
```

The client checks the returned objects by identifier, action and reach. Missing or incomplete
details cannot establish the requested mode. A client expecting a bounded credential also checks
for excess reach and unexpected independent scopes before using that token.
These objects authorize no writing and no management of Family in this example.
The token response and the access token are separate. A pod can supply authorization details
to its resource server through server-side state. It keeps grants out of the bearer.

For a new connection to several areas, the request can instead leave the selection to Alice.

```json
[
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "actions": ["read", "write"]
  }
]
```

If Alice selects Personal and Family, the response names both targets separately. Each object
has both actions. A read-only Family cannot satisfy one half of this request. The client can
use the returned identifiers for later edits and requests.

### Two ways to bind a rich request

**Open decision.** Keep ordinary connections app-wide in both variants.
Consider the same client and person on the same pod. Their app already holds `work#write`.
They now approve just `family#read` through a rich request.

| Effect | A. Live app delegation | B. Upper bound on this token |
|---|---|---|
| New ordinary grant | Add `family#read` to the pair | Add `family#read` to the pair |
| New rich token reads Family | Yes | Yes |
| New rich token writes Work | Yes | No |
| Old ordinary token for this pair | Can use both grants | Can use both grants |
| Rich token response | Would need to describe the actual wider assignment and its live semantics | Lists only `family#read` |
| A later addition to the pair | Can also benefit this token | Cannot extend this token's upper bound |
| Withdrawal of Family | Next read loses Family | Next read loses Family |

**A.** The server already checks live grants. This gives one authorization rule across devices.
The difficulty is [section 7](https://www.rfc-editor.org/rfc/rfc9396.html#section-7) and
[section 9](https://www.rfc-editor.org/rfc/rfc9396.html#section-9). The token response describes
assigned authorization details. The resource server enforces the approved authorization.
Reporting only the latest addition would misrepresent the token. Reporting the full current set
would expose unrelated rights and would go stale on a later addition. A profile for live delegation
would have to explain that effect to both the person and client. It also needs evidence that its
token and refresh behavior satisfies those sections. Until then keep this as a design alternative.
An issuer that only confirms a change to stored policy can use the small request instead.

In a pure A prototype, reject a token or refresh request that asks for a narrower assignment
the server cannot enforce. Return `invalid_authorization_details`. Never echo a narrower request
as a successful limit. An exchange that omits details would need to return the actual live
assignment, including Work. Stop if that exceeds the client's accepted authorization or the
refresh family's consent. Treating a narrowed request as a new token limit would introduce B.

**B.** The server checks both the token's approved limit and the current delegation on every
operation. It can bind the limit to a server-side token reference. Missing state fails closed.
Enforce the same limit on CRUD, the catalogue, grant management, queries, media and MCP.
A client loses other actions on this token and may need to keep separate credentials.
Another ordinary token still benefits from the addition. This choice limits one credential.
It cannot isolate two installations of the same app.

For B, a code exchange without details inherits its approved limit. A refresh without details
retains a limit no broader than the one the family was authorized for. Compare an explicit
request by action **and reach** under [section 6](https://www.rfc-editor.org/rfc/rfc9396.html#section-6).
For example, `family#read**` covers `family/trip#read`. It never covers `family#write`.
A narrower token request can reduce the issued token without changing the app's grants.
Bind refresh to the approved resources and scopes under
[RFC 9700 section 4.14.2](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14.2).

Under B, the limit starts at consent. A loss of the authority behind the approval invalidates
a pending code even if the person grants the same action again before exchange.
After issue the surviving limit can only shrink. If Alice withdraws Family access and grants
it later, the old bounded credential cannot regain it. The same applies to a deleted
grant on a context recreated at the same IRI. Checking the original limit against today's
grants alone fails this test. Track the surviving authority of the credential and its refresh family, or retire them
when that authority is lost. A separate uninterrupted recursive grant can still cover the same
path. It also continues to cover future children. If no approved authority survives, retire the
family and reject refresh with `invalid_grant`. Return the actual assigned details on every
successful rich token response, including refresh. An explicit token request needs concrete
identifiers from the approval. A token exchange cannot open another area selection.

In both variants, fresh app consent can benefit an old ordinary token again. A loss of
the person's own authority reduces the delegation under [`SPS-GRANT-015`](../../spec/core/grants.md#SPS-GRANT-015).
An independently granted `public-read` remains visible as a feature scope. A client seeking
only Family would omit it and check the response.

A useful deciding experiment is to test both variants with an ordinary token open in one
device and a rich request in another. Observe both credentials before and after a new grant,
withdrawal, refresh and an issuer restart. Require an unambiguous answer for each operation.
Do not advertise a single type that sometimes means A and sometimes B.

## Failure, privacy and recovery

| Condition | Candidate behavior |
|---|---|
| Unsupported rich profile in discovery | Offer a compatible explicit flow or stop. Never retry as a broader request. |
| Unknown detail type or field, malformed object, invalid action, foreign IRI, invalid combination within the array, or excessive token request | `invalid_authorization_details` under [sections 5](https://www.rfc-editor.org/rfc/rfc9396.html#section-5) and [8](https://www.rfc-editor.org/rfc/rfc9396.html#section-8) |
| Invalid short form, repeated parameter, or short form and rich form together | `invalid_request` |
| Named area unavailable, outside the person's reach, or insufficient authority for the complete request | Same unsatisfied result, `consent_required`. Reveal no target existence. Do not retry silently. |
| Person declines | `access_denied`. Keep unrelated grants. |
| `prompt=none` | Keep [the existing prompt rules](../../spec/core/auth.md#SPS-AUTH-040). An exact request needs complete standing authority. Return `consent_required` when selecting an area requires interaction. |
| Consent superseded before exchange | Refuse the code under [`SPS-AUTH-062`](../../spec/core/auth.md#SPS-AUTH-062). Never issue a misleading confirmation. |

Existing rules for client identity, redirect validation, state, PKCE, challenge handling and
resource binding continue to apply. A specific request can be unsatisfied even with public data
or an unrelated grant. That extends the [current failure condition](../../spec/core/grants.md#SPS-GRANT-014).
No error response should distinguish an unavailable private name from one the person cannot grant.

Names can disclose sensitive information. Keep details and receipts out of logs, referrers
and callback URLs. A deployment can use [pushed authorization requests](https://www.rfc-editor.org/rfc/rfc9126.html)
to keep names out of the browser URL. A client with sensitive names needs a protected transport
or a user selection that sends no names. See
[RFC 9396 sections 12 and 13](https://www.rfc-editor.org/rfc/rfc9396.html#section-12).
Bind the displayed choice to the submitting session and the single-use consent form.
Recheck authority at submission and exchange. For either token model, a withdrawal followed by a
new approval supersedes an earlier code. Comparing just the final permission strings misses
that change.

## Existing clients and migration

The [current five permissions](../../spec/core/grants.md#2-permissions) have different meanings.
Interpret an old grant using its source revision. Expand it once into the following equivalent
rights at the **same anchor**.

| Old grant | Equivalent grants in this design |
|---|---|
| `read` or `read**` | Same permission |
| `write` | `read` and `write` |
| `write**` | `read**` and `write**` |
| `manage` | `manage**`, including at the namespace |

A bare string cannot identify its generation. Version stored and exchanged representations
before accepting the new semantics. Preserve independent reasons for the same right.
For example, withdrawing an old write grant must leave a separately granted read in effect.
Preserve existing restrictions and revocations during upgrades and rollback. Refuse ambiguous
imports. Never reconstruct old authority from a service's name or today's provisioning defaults.

An old reader can silently ignore a version field. Isolate the new representation so old
components reject it or cannot reach it. Block mixed readers and downgrade once independent
grants exist unless conversion can preserve every permission and denial. A write-only collector
would gain reading under the old interpretation. A local manager would gain the whole subtree.
If exact recovery is impossible, stop the downgrade. Test this with a mixed fleet before rollout.

Where a grant management API exists, an old unversioned request retains the old meaning.
Translate reads, additions, replacements and removals only when the translation is lossless.
Otherwise refuse the operation. For example, an old replacement of all permissions can erase
a new write-only grant that the old console cannot represent.

Under B, grants alone cannot establish that a downgrade is safe. Suppose the app can read and
write Work, but a token can only read Family. Both area grants can be translated exactly.
A server that checks only the pair would now allow the token to write Work. Keep old components
from accepting bounded codes, tokens or refresh families unless they enforce the limits.
If that isolation is unavailable, retire those credentials irreversibly before downgrade.

| Client | Compatibility boundary |
|---|---|
| App that asks for no grant or only for `offline_access` | Keep its ordinary consent flow. Send no new grant values in OAuth `scope`. |
| App using a strict catalogue decoder | Upgrade decoders before exposing new combinations. Check membership and each action independently. Support management alone already under today's contract. |
| App presenting many areas | Keep origins on edits. A combined read is insufficient evidence of the write target. |
| Provisioned service | Keep [client credentials](../../spec/core/auth.md#SPS-AUTH-032) free of grant requests. Migrate its actual grants. Provision future services with the actions they need. |
| Generic MCP host | Keep the resource's scope list limited to ordinary, compatible features. Exercise the no-scope challenge and refresh. |
| Hosted MCP bridge | Test its upstream pod connection separately from the downstream host. Project read and write authority independently. |
| Owner console | Discover the new request form. Require explicit proof of namespace authority. An old `#manage` string has the old meaning only in its original profile. |

The [MCP scope selection strategy](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization#scope-selection-strategy)
can lead a generic client to ask for every advertised resource scope. Keep administration out of
that list. Neither the short form nor a rich request is a prerequisite for existing MCP clients.
A manager alone still lacks data access. A write-only client may be able to submit a write even
when a tool that reads before editing cannot complete. The same issue applies to SDK editors.

For an unnegotiated connection, keep a combined “Read and edit” choice with both effects
visible. Do not introduce write-only grants through that path. An existing pair can still hold
an independent grant from another session. Return its true catalogue even then. Consumers that
reject that catalogue need an update. This is a breaking revision for those consumers.
Management without read or write is already valid today. That incompatibility predates this design.

Roll out tolerant readers first. Then migrate grants and update writers, service provisioning
and consent together. Advertise the new profile only after every relevant resource server
can enforce it. A pod with incompatible consumers can stay on the old revision.
Do not fabricate read access for a write-only context to satisfy an old decoder.

## What adoption would have to settle

The [vision](../vision.md) favors a small baseline. The shared meaning of a grant, its reach and
the effect of revocation belong wherever that grant model is advertised. The current core
includes contexts. The [lifecycle API](../../spec/modules/context-management.md) remains optional.
Ordinary access can work without a context-aware client. The choice of storage, UI, SDK methods
and service provisioning remains local. The short form is a candidate for interoperable
consent. Rich requests would be optional and discoverable. All standards links here are
informative until a separate [adoption decision](../../GOVERNANCE.md#how-a-change-is-made).

| Contract area | Observable change to review |
|---|---|
| [Grants](../../spec/core/grants.md#SPS-GRANT-005) | Replace the five-action table, namespace restrictions and inheritance examples. Revisit SPS-GRANT-005 to 009, 013, 014, 028 and 034. Keep immediate loss, deletion and no silent expansion. |
| [Contexts](../../spec/core/contexts.md#SPS-CTX-033) and [visibility](../../spec/core/index.md#SPS-CORE-017) | Change the catalogue visibility exception and examples. Define the namespace assertion and its vocabulary. Exercise SPS-CTX-024, 033, 034 and 039, including an empty registry. |
| [Auth](../../spec/core/auth.md#SPS-AUTH-024) | Specify request discovery, results, errors and replay. Recheck SPS-AUTH-010, 024, 026, 029, 031, 032, 040, 062 and 072. Keep the [protocol profiles](protocol-profiles.md) and their separate consent questions distinct. |
| [CRUD](../../spec/core/lod-crud.md#SPS-CRUD-007), [Find](../../spec/core/find.md), [SPARQL](../../spec/core/sparql.md) and [media](../../spec/modules/media.md) | Check write-only response disclosure, conditional requests, merged reads, source choice and visibility of bytes. |
| [Lifecycle](../../spec/modules/context-management.md#SPS-CTX-019) and [MCP](../../spec/modules/mcp.md#SPS-MCP-018) | Check management of child paths, destructive removal, authorization replay and the projection of each action. |
| [Contract views](../../openapi/README.md) | Revise affected schemas, vocabulary examples, requirement identifiers, generated index, fixtures and downstream citations with any adopted change. |

A small set of counterexamples separates the choices.

- Give an app read in one area and write in another. A request for both together still needs
  one common target. Declining it leaves the two older grants alone.
- Add a private child after consent. Only the matching recursive action reaches it.
  A sibling that shares a prefix remains outside.
- Give a manager flat authority. Creating a child, adding a recursive grant or removing one
  indirectly fails. A recursive manager can act within its full reach.
- Test the console on an empty pod, then create the first area. Its namespace authority works
  in both states. A collection of local grants never produces the same confirmation.
- Move the destination for new tasks while an old task is open. An edit stays in the source.
  Deleting that source cannot redirect the edit.
- Exercise all seven non-empty combinations of the three catalogue flags. A management-only
  entry and a write-only entry reveal no statements.
- Ask for two actions on different named targets. No permission crosses between them.
  Fail an unfulfillable group without committing the other group.
- Compare both rich-token variants with the same prior grant. Check the actual data operations
  as well as the response. A successful JSON round trip alone cannot decide between them.
- Lose the callback after approval. Verify the change from an older ordinary connection.
  Withdraw and regrant before redeeming the first code. The old code still fails.
- Try to send a bounded credential to a component from the previous revision. An upgrade
  boundary that lets the old component grant additional access fails this test.

The following decisions can be tested independently of how an app implements invitations.

- Does the short form justify its extra protocol fields and the catalogue assertion?
- Which rich-token behavior can meet both the product needs and RFC 9396?
- Should a grant take effect when the person approves or when the app redeems the code?
- Which write outcomes can a caller learn without read access?
