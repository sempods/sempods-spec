# Ask for access to named areas or the whole pod

**Partly adopted. Non-normative.** This record keeps the reasons that the specification does not
state, and the two parts that are still proposed.

| Part | Status |
|---|---|
| [Five permissions](#five-permissions) | Adopted under [#184](https://github.com/sempods/sempods-spec/issues/184) in [grants.md §2](../../spec/core/grants.md#2-permissions) |
| [Requests for named areas](#named-requests) and the [end of earlier connections](#grants-on-all-devices) | Adopted under [#185](https://github.com/sempods/sempods-spec/issues/185) in [auth.md §§4–7](../../spec/core/auth.md#asking-for-named-access) |
| [A policy decides instead of the person](#when-the-pod-decides) | Proposed, without an adoption issue |
| [Requests without a target](#later-work-on-the-default-context) | Proposed. [#68](https://github.com/sempods/sempods-spec/issues/68) owns the work on the default context. |

[sempods-kotlin#610](https://github.com/sempods/sempods-kotlin/issues/610) owns the design
discussion. See the [initial review](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6460158049),
the [review of the proposed scope](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6461382360)
and the [review of grants across devices](https://github.com/sempods/sempods-spec/pull/183#pullrequestreview-6476552289).
The consent dialog calls each context an **area**, and so does this text.

## Five permissions

The permissions `read`, `read**`, `write`, `write**` and `manage**` are specified in
[grants.md §2](../../spec/core/grants.md#2-permissions). Each action stands on its own. This section
keeps the reasons.

**Writing without reading.** An app can submit data without browsing it.
[Web Access Control](https://solidproject.org/TR/wac#access-modes) also separates `acl:Read`
and `acl:Write`. It has a distinct `acl:Append` mode for adding data, which sempods leaves out.

**A write still answers as usual.** A writer without read access gets the
[ordinary answers](../../spec/core/lod-crud.md#writing-without-reading) and no statements. The app
needs to know whether its write succeeded, and create-if-absent has to keep working. The price is
that the app can test whether a value it guesses is stored. Hiding that would need separate answers
for writers without read access.

**A writer sees the context's description.** The
[registry](../../spec/core/contexts.md#SPS-CTX-024) treats readers, writers and managers alike. A
writer can see the name of its target and whether that target is public.

**No pod-wide writing.** The namespace accepts `read**` and `manage**`. Pod-wide writing waits for a
concrete use case.

**One name for administration.** Administration always includes descendants, so it carries `**` like
the other recursive permissions.

### What the person approves

The usual choices are “Read” and “Read and edit”. The second gives both `read` and `write`.
Offer “Write only” when an app asks for it. Explain that writing can replace or delete data.
For administration, explain which areas the app can share and whether changes need confirmation.
Grants the app gives others can outlast its connection.
See [SPS-AUTH-072](../../spec/core/auth.md#SPS-AUTH-072).

Show the lifetime choice in every dialog. It applies to the connection. The
[grants](../../spec/core/grants.md#SPS-GRANT-038) can outlast it, so a dialog can say: “This gives the
app access on all your devices until you withdraw it.”

## Named requests

[auth.md](../../spec/core/auth.md#asking-for-named-access) specifies the request, the consent, the
answer and the prompts. [Worked cases](../../examples/grants/requests.yaml) show requests, consents
and repeated sign-ins.

**Why RFC 9396 and not `scope`.** An
[OAuth scope token](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.3) can only contain ASCII.
A context path can contain `grüße` and
[excludes percent encoding](../../spec/core/contexts.md#SPS-CTX-013). RFC 9396 already has the
request, the discovery, the error and the answer.

**Why the pod reports grants in every token response.** The first design reported them only on
connections that began with a named request. Then a pod has to remember for each connection how it
began, through every refresh. Two devices with the same grants would also get different answers. RFC
9396 [leaves the content](https://www.rfc-editor.org/rfc/rfc9396.html#section-7) to the server when
the token request names none.

**Why the chapter has no error list.** RFC 9396
[already refuses](https://www.rfc-editor.org/rfc/rfc9396.html#section-5) unknown types and fields,
missing fields and invalid values. It says nothing about an empty array, so the chapter does. Such a
request would open a dialog with nothing to offer. The first design also refused two objects for the
same area. Their actions simply add up.

**Why a named consent only adds.** An app names what it needs for one task. Its other grants are not
part of that question. If a missing name withdrew a grant, each request would have to repeat
everything the app holds.

**Why a returning app is compared only with its own grants.** The first design asked again only if the
person could give more than the app holds. The answer to a silent request then told the app what else
the person may access. The price of the simpler rule is a dialog for an app that keeps asking for more
than the person can give. The app avoids it by asking for the grants it received.

## Grants on all devices

A pod checks the [current grants of the app and person](../../spec/core/grants.md#SPS-GRANT-002) on
every request. So an approval on one device reaches all of them. Limiting grants to one connection
was considered and dropped. The person would have to understand two levels, and the dialog would come
back on every new device.

One case needs a rule. A console on a borrowed computer can read Notes, and Alice forgets about it.
Later she lets the console administer Family on her phone. The app could use that right to share
Family with others. Those grants stay after she disconnects the app. So a pod
[ends the earlier connections](../../spec/core/auth.md#SPS-AUTH-082) when administration grows. Added
reading or writing leaves them open.

The rule has a limit. While Alice's own pod session on the borrowed computer lasts, the console can
sign in again there without a dialog.

This is an exception to [keeping connections on other devices](https://github.com/sempods/sempods-spec/issues/142).
The [OpenID Grant Management draft](https://openid.net/specs/oauth-v2-grant-management-ID1.html)
also calls for invalidating existing refresh tokens on `merge` for confidential clients.
Immediate refusal of access tokens is a sempods choice.

## When the pod decides

A pod can let its policy decide which apps act with the person's current rights instead
of asking for individual consent. For example, Bob's organization installs a search app.
When Bob joins Team B, the app can search Team B's area immediately. A pod that uses
this model does not advertise the named request type. Apps use the
[catalogue](../../spec/core/contexts.md#SPS-CTX-034) to learn their access. This would require an exception to
[SPS-GRANT-019](../../spec/core/grants.md#SPS-GRANT-019). Its adoption also has to review the consent
rules in SPS-GRANT-013 and 036.

## Compatibility

The adopted permissions change two parts of the [decision under #156](manage-administration.md).
Writing is independent of reading. Administration keeps its reach and takes the name
`manage**`. Interpret stored grants by their source revision. Keep each anchor and preserve
withdrawals. An old reader could silently give a write-only app permission to read.

| Earlier permission | Equivalent |
|---|---|
| `read` or `read**` | Unchanged |
| `write` | `read` and `write` |
| `write**` | `read**` and `write**` |
| `manage` as adopted under #156 | `manage**` |
| `manage` before #156 | `read**` and `write**`. The owner grants administration afresh under the [earlier migration decision](manage-administration.md#migration). |

Check all seven nonempty combinations of catalogue flags. The
[TypeScript decoder](https://github.com/sempods/sempods-typescript/issues/514) rejects the
whole catalogue for a write-only or management-only entry. Management alone is already valid.

Named requests are optional, and ordinary apps keep their flow. A client that needs proof of a
specific grant stops if the pod does not list the type. Every pod has to end earlier connections when
administration grows, also one that offers only ordinary consent.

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
