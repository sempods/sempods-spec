# Authorization and client identity

How an application or an agent gets a token a pod will accept, and what a pod may conclude from it.
What that token then *permits* is [`grants.md`](grants.md); this chapter stops at the point where a
caller is identified.

**Status: this text decides, and can still change.** See [`../../GOVERNANCE.md`](../../GOVERNANCE.md).

Profiles: OAuth 2.1 and RFC 6749, RFC 7636 (PKCE), RFC 7591 (Dynamic Client Registration),
RFC 8252 §7.3 (native app redirect URIs), RFC 10017 (BCP 212, browser-based applications),
RFC 9728 (Protected Resource Metadata), RFC 8414 (Authorization Server Metadata), RFC 9470 (Step Up
Authentication Challenge), OIDC Core 1.0 §3.1.2.1 (`prompt`).
[RFC 9396](https://www.rfc-editor.org/rfc/rfc9396.html) §§2–8, 10, 12 and 13 (Rich Authorization
Requests) apply to a pod that offers [named access](#asking-for-named-access). Error codes are
[`index.md`](index.md) §5. [SPS-AUTH-073](#SPS-AUTH-073) defines the response when a
request for feature scopes succeeds with none granted.

## 1. Flows

<a id="SPS-AUTH-001"></a>
**`SPS-AUTH-001`** — The only user-facing flow an implementation MUST support is OAuth 2.1
Authorization Code. An implementation MUST NOT accept the implicit flow or the resource owner
password credentials grant.

<a id="SPS-AUTH-002"></a>
**`SPS-AUTH-002`** — An implementation MUST support the Client Credentials grant for service clients
(§4), and MUST NOT offer it to any other class of client.

## 2. Client identity has three shapes

Prescribing the wrong one produces a client that cannot connect, so the distinction is a question
about the client's *role*, not about its label.

| Shape | Who | Registration |
|---|---|---|
| `did:web:*` | an application with a stable HTTPS origin | none — the identity *is* the origin |
| `dyn:*` | an end-user client with no origin of its own | RFC 7591 dynamic registration |
| service client | a backend acting as itself, with grants the pod gives it | implementation-defined |

### `did:web:*` — origin-bound

<a id="SPS-AUTH-003"></a>
**`SPS-AUTH-003`** — A `did:web:` client identifier MUST be parsed locally and structurally. An
implementation **MUST NOT** dereference it, MUST NOT fetch a DID document, and MUST NOT fetch a
client-metadata document.

This is the strongest `MUST NOT` in the chapter, and the one an implementer is most likely to
"correct". Fetching buys no security: the identifier is an assertion either way, and the only thing
that makes it meaningful is that the authorization code goes nowhere but that origin — which is a
local check. What fetching costs is an SSRF surface in the login path, a cache to keep coherent, and
a third party whose downtime becomes a sign-in outage.

<a id="SPS-AUTH-004"></a>
**`SPS-AUTH-004`** — A `did:web:` client's `redirect_uri` MUST match the identifier's host **and**
port.

<a id="SPS-AUTH-005"></a>
**`SPS-AUTH-005`** — A path-scoped identifier MUST be matched **per path segment**. `did:web:example.org:mcp`
covers `/mcp` and `/mcp/cb`; it MUST NOT cover `/mcp-other/cb`.

A raw `startsWith` is wrong here for the same reason it is wrong for `#manage**`
([`SPS-GRANT-007`](grants.md#SPS-GRANT-007)), and the consequence is worse: two services sharing a
host would receive each other's authorization codes.

<a id="SPS-AUTH-006"></a>
**`SPS-AUTH-006`** — An identifier naming a loopback origin MUST be refused outside development, and
the refusal MUST be evaluated **before** the host-and-port match that would otherwise accept it.

A `did:web:` is asserted, not issued. Without this, anyone may claim `did:web:localhost%3A5173` and
route a code to whatever happens to be listening on that port on the user's machine.

<a id="SPS-AUTH-007"></a>
**`SPS-AUTH-007`** — An implementation MUST NOT require a `did:web:` client to register.

### `dyn:*` — dynamically registered

<a id="SPS-AUTH-008"></a>
**`SPS-AUTH-008`** — An implementation MUST offer RFC 7591 dynamic client registration at
`POST {pod}/_system/auth/register`. A public client registered with
`token_endpoint_auth_method=none` MUST receive an identifier prefixed `dyn:`.

<a id="SPS-AUTH-009"></a>
**`SPS-AUTH-009`** — A `dyn:` client registers with `token_endpoint_auth_method=none`. PKCE is
therefore REQUIRED for it, and an implementation MUST reject an authorization request from a `dyn:`
client that carries no `code_challenge`.

<a id="SPS-AUTH-010"></a>
**`SPS-AUTH-010`** — An implementation MUST render the consent screen for every **interactive**
`dyn:` authorization request, regardless of existing grants and regardless of any `prompt` value
other than `none`. Existing grants SHOULD arrive pre-selected, so that the common path is a single
confirmation.

`prompt=none` is the exception, and it has to be: it means *show nothing*
([`SPS-AUTH-039`](#SPS-AUTH-039)), so "always show the screen" and "show no screen" cannot both hold.
The resolution is already in [`SPS-AUTH-040`](#SPS-AUTH-040) — a `dyn:` client never auto-grants, so
`prompt=none` from one is `consent_required`, which is the non-interactive way of saying what the
screen would have asked.

<a id="SPS-AUTH-011"></a>
**`SPS-AUTH-011`** — An implementation MUST NOT issue a service token to a `dyn:` client. A
registration response with a `dyn:` identifier MUST NOT advertise `client_credentials`.

The asymmetry with `did:web:` is deliberate. A dynamic client reaches `/authorize` only because the
person just triggered the flow, so a confirmation is what they expect; an origin-bound client
reaches it from background-facing UI, where an unavoidable dialog is disruptive.

### Service clients

A service is a backend that acts as itself, with no person behind it. For example, an event service
works in an area `events` of a pod. It holds `events#read**`, `events#write**` and
`events#manage**`. So it can create private and public contexts in `events`, and read and write them,
while nobody is signed in.

How a service is registered, who gives it grants and whether it may hold `manage**` are the pod's own
choices. A service can also register without grants and receive access later. Its current grants
decide each request ([`SPS-GRANT-002`](grants.md#SPS-GRANT-002)). The pod tells the service the IRI
of its area; the service does not build it from its own identifier
([`SPS-CTX-002`](contexts.md#SPS-CTX-002)). A pod should store a service's secret only as a slow
one-way hash, and show it only once, when it is issued.

<a id="SPS-AUTH-016"></a>
**`SPS-AUTH-016`** — The pod MUST NOT let its response time reveal whether a client identifier is
registered. A request that names an unknown client MUST take as much work as one that names a known
client.

<a id="SPS-AUTH-017"></a>
**`SPS-AUTH-017`** — In a service token, `sub` MUST be the client identifier, and the token MUST be
marked as belonging to the service class. A service token MUST NOT represent a person.

Work done for a person belongs in the Authorization Code flow. A service token names no person, so
no one can attribute its operations to a person.

## 3. Redirect URIs

<a id="SPS-AUTH-018"></a>
**`SPS-AUTH-018`** — A redirect URI MUST be absolute, MUST NOT carry a fragment, MUST use `https`
on any host, and MAY use `http` only on a loopback address.

Absolute and fragment-free are RFC 6749 §3.1.2 unchanged. The scheme half is not: §3.1.2.1 only
says the redirection endpoint `SHOULD` require TLS, and this requirement raises that to a `MUST` with
OAuth 2.1, then re-opens plain `http` for the loopback case RFC 8252 §7.3 describes. A reader
distinguishing inherited behaviour from this specification's own should read the first two clauses
as the profile and the last two as the deviation.

<a id="SPS-AUTH-056"></a>
**`SPS-AUTH-056`** — A redirect URI MUST NOT carry `code`, `response` or `state` as a query
parameter.

RFC 6749 §3.1.2 permits a query component, and `SPS-AUTH-055` requires an implementation to
preserve it. This is where that permission stops, and the reason is the fragment's: those three
names belong to the authorization response. An implementation that builds a response either
overwrites what the address already carried — breaking the client that registered it — or leaves it
in place, and then hands that client a value it cannot distinguish from the response's own — the
`code` this server issues, or the `state` the client itself chose and RFC 6749 §4.1.2 obliges this
server to return unchanged. A redirect URI registered as `…/cb?state=x` receives its own `x` back
as the `state` of a request that carried none; one registered as `…/cb?code=old` can, depending on
how the response is assembled, arrive carrying two codes. Which of the two such a client redeems is
a property of its parser rather than of this protocol, and that is the situation the prohibition
removes.

`error` and `error_description` are deliberately not prohibited. A client that registers them can
only confuse itself, and no other client's response is reachable through them.

<a id="SPS-AUTH-057"></a>
**`SPS-AUTH-057`** — A query parameter counts as one of `SPS-AUTH-056`'s prohibited names when its
name, percent-decoded and matched case-sensitively, equals that name — whether or not the parameter
carries a value.

One recognition rule, and three spellings decide whether an implementation has it right. `?CODE=`
is a different parameter and stays acceptable, because it is not the `code` any client reads;
`?%63ode=` reaches the client as `code`, so it is one; and `?code` with no `=` is still that name.
Decoding is per parameter name rather than over the whole query — decoding the query first would
split a value such as `?next=a%26state%3Dx` into a parameter that was never there.

<a id="SPS-AUTH-019"></a>
**`SPS-AUTH-019`** — An implementation MUST apply `SPS-AUTH-018` and `SPS-AUTH-056` at registration
as well as at authorization, so that an address a login could never honour is refused when it is
first offered rather than at first use.

<a id="SPS-AUTH-020"></a>
**`SPS-AUTH-020`** — A loopback redirect URI MUST be matched with its port ignored (RFC 8252 §7.3).
A non-loopback redirect URI MUST be matched with its port significant.

## 4. Authorization request

<a id="SPS-AUTH-021"></a>
**`SPS-AUTH-021`** — An implementation MUST serve `GET {pod}/_system/auth/authorize` accepting
`response_type=code`, `client_id`, `redirect_uri`, `state`, `code_challenge`,
`code_challenge_method`, and OPTIONAL `scope` and `prompt`.

<a id="SPS-AUTH-022"></a>
**`SPS-AUTH-022`** — Where a `code_challenge` is present, `S256` MUST be the only accepted method,
and the method name MUST be compared case-sensitively (RFC 7636 §4.3). `plain`, `s256` and an absent
method MUST all be refused.

<a id="SPS-AUTH-023"></a>
**`SPS-AUTH-023`** — PKCE is RECOMMENDED but NOT REQUIRED for a `did:web:` client. An implementation
MUST NOT reject a `did:web:` authorization request solely because it carries no `code_challenge`.

<a id="SPS-AUTH-024"></a>
**`SPS-AUTH-024`** — The standard delegation flow MUST NOT require a `scope` parameter naming
contexts. The authorizing person selects each context and its permission at consent time, such as
`notes#read` or `family#write**`.

<a id="SPS-AUTH-025"></a>
**`SPS-AUTH-025`** — The implementation MUST handle authorization success and error responses per
[RFC 6749 §§4.1.2 and 4.1.2.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.1.2),
including validation of the client's `redirect_uri` and, in responses sent to that client,
echoing `state` unchanged only when supplied in the authorization request.

[RFC 6749 §4.1.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-4.1.1) recommends `state`;
it is not a required request parameter. Success carries `code`; a redirectable failure carries
`error`, with optional `error_description` and `error_uri`. Both responses echo a supplied `state`;
without it, neither adds one. For a missing or invalid client identifier, or a missing, invalid or
mismatching redirect URI, the RFC prohibits automatically redirecting to the invalid client URI.
How the server informs the resource owner, including a server-owned error page, its status and
representation, is implementation-defined. Optional `state` does not remove the client's CSRF
protection obligations under
[RFC 6749 §10.12](https://www.rfc-editor.org/rfc/rfc6749.html#section-10.12).

Validation uses the `did:web:` origin/path rules (`SPS-AUTH-004`, `SPS-AUTH-005`) or the `dyn:`
client's registered address. A `did:web:` client needs no registration (`SPS-AUTH-007`).

<a id="SPS-AUTH-055"></a>
**`SPS-AUTH-055`** — The response parameters MUST be **added to** the redirect URI's query
component per RFC 6749 §4.1.2, preserving any component it already carries. An implementation MUST
NOT construct the redirect by appending `?` to the registered value.

A registered address may legitimately carry a query — `https://app.example/cb?tenant=a` is an
ordinary redirect URI. Appending `?code=…` to it produces a second `?`, which puts the
authorization response inside the value of `tenant` and loses the code.

Preserving a component the client chose is safe only because
[`SPS-AUTH-056`](#SPS-AUTH-056) keeps the response's own names out of it. Without that
prohibition this requirement is what makes a registered `code` reach the client alongside the
issued one.

### Asking for named access

Alice edits her lists in a task app and wants to share them. The app already knows from the
[catalogue](contexts.md#SPS-CTX-034) that they are in `apps/tasks`. It asks to administer that
context and nothing else. For this, it adds the parameter `authorization_details` to its
authorization request:

```json
[
  {
    "type": "https://schema.sempods.org/authorization/context-access",
    "identifier": "https://example.org/alice/_system/contexts/apps/tasks",
    "actions": ["manage**"]
  }
]
```

A console for the whole pod names the context namespace
`https://example.org/alice/_system/contexts` instead. An app that does not know its target leaves
the parameter out, and the person selects the contexts at consent
([`SPS-AUTH-024`](#SPS-AUTH-024)).

Offering this is the pod's choice. An app reads the pod's metadata first, because a pod that does
not know the parameter ignores it ([RFC 6749 §3.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.1)) and
shows an ordinary consent.

<a id="SPS-AUTH-074"></a>
**`SPS-AUTH-074`** — An authorization server that accepts authorization details of the type
`https://schema.sempods.org/authorization/context-access` MUST list this type in
`authorization_details_types_supported` of its [metadata](#SPS-AUTH-066). Any other authorization
server MUST NOT list it.

<a id="SPS-AUTH-075"></a>
**`SPS-AUTH-075`** — An authorization server that lists this type MUST answer
`invalid_authorization_details` to an authorization request whose `authorization_details` is an empty
array. It MUST accept an object of this type only if it has exactly these three fields:

- `type` is the type IRI.
- `identifier` is a string that [`SPS-GRANT-005`](grants.md#SPS-GRANT-005) allows as an anchor on
  this pod.
- `actions` is a nonempty array of distinct permissions. Each one forms a grant with `identifier`
  that [`SPS-GRANT-005`](grants.md#SPS-GRANT-005) and [`SPS-GRANT-006`](grants.md#SPS-GRANT-006)
  allow.

[RFC 9396 §5](https://www.rfc-editor.org/rfc/rfc9396.html#section-5) defines the same error for every
other object. `scope` still asks for features such as `public-read` and for `offline_access`.

| The app names | Outcome |
|---|---|
| `read` on `notes` in one object and `write` on `notes` in another | It asks for both. |
| `write**` on the namespace | `invalid_authorization_details`: the namespace takes only `read**` and `manage**` |
| `manage` on `family`, or `read` twice in one object | `invalid_authorization_details` |
| An object whose `actions` is missing or empty | `invalid_authorization_details` |
| Nothing: the array has no object | `invalid_authorization_details` |
| `notes#read` as the `identifier` | `invalid_authorization_details`: the permission belongs in `actions`, and a context IRI has no fragment ([`SPS-CTX-013`](contexts.md#SPS-CTX-013)) |
| An object without `identifier`, or with a field this type does not have | `invalid_authorization_details` |
| A context of Bob's pod, in a request to Alice's pod | `invalid_authorization_details` |
| A context that does not exist on this pod | No error. The consent leaves it out ([`SPS-AUTH-079`](#SPS-AUTH-079)). |

A context name can be private, and this request passes through the browser.
[RFC 9396 §13](https://www.rfc-editor.org/rfc/rfc9396.html#section-13) says how to keep it from
leaking.

## 5. Consent

At consent, the person decides what an application receives
([`SPS-GRANT-013`](grants.md#SPS-GRANT-013)). The grants belong to the application and the person
([`SPS-GRANT-002`](grants.md#SPS-GRANT-002)). So what Alice approves on her phone also holds for the
same application on her laptop.

<a id="SPS-AUTH-072"></a>
**`SPS-AUTH-072`** — Where a person delegates `manage**`, the consent MUST say that the application
can give others access to data within its reach. It MUST also say whether the application's changes
need the person's approval. Where the approval ends earlier connections
([`SPS-AUTH-082`](#SPS-AUTH-082)), the consent MUST say that too.

For example: "This app can give others access to `family` and everything below it. It does not ask
you each time." On a pod that asks for no approval, delegating `manage**` accepts such standing
changes. A grant the application adds stays until someone withdraws it, also after the delegation
ends.

<a id="SPS-AUTH-026"></a>
**`SPS-AUTH-026`** — Submitting a consent decision MUST require two independent things: a session
established on the pod's own origin, and a token minted for that one consent screen and accepted
only once.

Neither alone is enough, and the reason is not defence in depth for its own sake. A screen token
lifted out of a page cannot be spent without the session; the session alone does not imply consent
to anything. The single-use half is what stops a replay: a form sent twice could bring back access
the person has withdrawn in between.

<a id="SPS-AUTH-076"></a>
**`SPS-AUTH-076`** — The pod MUST bind that token to the authorization request its screen shows. It
MUST reject a submission that names another client, `redirect_uri`, `state`, PKCE challenge or
`authorization_details`. It MUST also reject a submission that selects access the screen did not
offer. It MUST NOT redirect a rejected submission to a client.

The pod rejects such a submission as a whole. A person who loses authority while the screen is open
is another case: the pod applies the loss and keeps the rest
([`SPS-GRANT-018`](grants.md#SPS-GRANT-018)).

### Ordinary and named consent

A task app holds `notes#read`. It asks for `read` and `write` on `family`, and Alice approves
reading only. The app now holds `notes#read` and `family#read`. Without `authorization_details`,
Alice would have edited the app's whole access in one place.

| | Request | What the person decides |
|---|---|---|
| **Ordinary consent** | without `authorization_details` | everything the application may do on this pod |
| **Named consent** | with `authorization_details` | what the application receives in addition |

A dialog that asks only about [one change](#approving-a-change) is neither of the two. There the
person decides on the change and not on the application's grants.

<a id="SPS-AUTH-077"></a>
**`SPS-AUTH-077`** — When the person confirms an ordinary consent, the pod MUST replace the
application's grants with the result of [`SPS-GRANT-013`](grants.md#SPS-GRANT-013) for the confirmed
selection. An empty selection removes them all.

<a id="SPS-AUTH-078"></a>
**`SPS-AUTH-078`** — When the person confirms a named consent, the pod MUST add the result of
[`SPS-GRANT-013`](grants.md#SPS-GRANT-013) to the application's grants. It MUST keep every grant the
application already holds.

<a id="SPS-AUTH-079"></a>
**`SPS-AUTH-079`** — A named consent MUST offer only access that the request covers and the person
can delegate. It MUST NOT offer a grant anchored at a context that is not registered. It MUST NOT
say whether a named context it leaves out exists.

<a id="SPS-AUTH-080"></a>
**`SPS-AUTH-080`** — Where a named consent offers a grant anchored at the context namespace, the
person MUST be able to decide on it separately from everything else.

<a id="SPS-AUTH-081"></a>
**`SPS-AUTH-081`** — The pod MUST leave the application's grants and connections as they are in each
of these cases:

- The person refuses a request.
- The person approves only [a change](#approving-a-change).
- The pod rejects a submission.

In the following examples, the console already holds `notes#read`.

| The console names | The person | Outcome |
|---|---|---|
| `manage**` on the namespace, on an empty pod | Alice, the owner, approves | The console holds `notes#read` and `{pod}/_system/contexts#manage**`. |
| `manage**` on the namespace | Bob administers only `family` and approves | The console holds `notes#read` and `family#manage**`. |
| `read` on `family`, `read` and `write` on `notes` | Alice declines `family` | The console holds `notes#read` and `notes#write`. |
| `read` on `notes` | Alice declines it | The console keeps `notes#read`. She can withdraw it in an ordinary consent. |
| `read` on `family` | Alice cancels | `access_denied` ([`SPS-AUTH-025`](#SPS-AUTH-025)). The console keeps `notes#read`. |
| `read` on `diary`, which does not exist or which Bob cannot delegate | Bob is offered nothing | `consent_required` in both cases ([`SPS-GRANT-014`](grants.md#SPS-GRANT-014)). The console keeps `notes#read`. |

### When administration grows

Alice opens a console on a borrowed computer to read `notes`, and forgets about it. Later she lets
the same console administer `family`, on her phone. The console on the borrowed computer has to sign
in again.

A **connection** is what one authorization gives an application: its code, its access tokens and its
refresh tokens.

<a id="SPS-AUTH-082"></a>
**`SPS-AUTH-082`** — When a consent widens the reach of the application's `manage**` grants, the pod
MUST end every earlier connection of this application and this person on this pod. From the approval
on, it MUST reject the codes, access tokens and refresh tokens of those connections, under every
equivalent identity URI it holds for the person. It MUST also reject a token that an exchange of such
a code or refresh token returns after the approval.

This holds for both kinds of consent. [Reach](grants.md#SPS-GRANT-033) includes contexts that do not
exist yet. The new connection works, and so do the person's own session at the pod and the
connections of other applications.

An application whose connection ended starts a new authorization. It needs no new approval where the
[prompt rules](#7-prompt) allow that. So the borrowed computer stays out only if Alice's own session
at the pod has ended there. While that session lasts, the console can sign in again without a dialog.

| The console holds | Alice approves | Earlier connections |
|---|---|---|
| `notes#read` | `family#manage**` | end |
| `family#manage**` | `family#manage**` again, or `family/kids#manage**` | stay |
| `family#manage**` | `family-archive#manage**` | end |
| `family#manage**`, and `family` is the only context | `{pod}/_system/contexts#manage**` | end, because it also reaches every later context |
| `family#manage**` | `notes#read`, or only another connection lifetime | stay. They can read `notes` from the next request on ([`SPS-GRANT-002`](grants.md#SPS-GRANT-002)). |

An ended connection answers like any rejected credential:

| Situation | Outcome |
|---|---|
| The borrowed computer sends its access token, which would be valid for another hour | `401` with `invalid_token` ([`SPS-CORE-015`](index.md#SPS-CORE-015)) |
| It sends its refresh token, or a code from before the approval | `invalid_grant` ([RFC 6749 §5.2](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.2)) |
| Its refresh was under way when Alice approved, and the answer arrives later | The pod rejects the new tokens too. |
| The phone loses its network before it receives the new code | The grant stands, and the earlier connections have ended. The phone signs in again. |

### Approving a change

A pod can ask the person to approve a change before it makes it. Which changes need an approval is
the pod's choice.

For example, Alice's console holds `family#manage**` and sends
`PUT {pod}/_system/contexts/family/trip`. The pod wants Alice to approve this creation, so it
answers:

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="insufficient_user_authentication",
  resource_metadata="https://example.org/alice/.well-known/oauth-protected-resource"
```

The console sends Alice through a new authorization. The pod shows her the change: create
`family/trip`, private. She approves it. The console keeps its grants
([`SPS-AUTH-081`](#SPS-AUTH-081)). It sends the same request with its new token, and the pod creates
the context.

<a id="SPS-AUTH-069"></a>
**`SPS-AUTH-069`** — Where the pod requires the person's approval for a change, it MUST answer
`401` with the error `insufficient_user_authentication` of RFC 9470 and the `resource_metadata` of
[`SPS-AUTH-064`](#SPS-AUTH-064). It MUST give this answer only after the request passed
authorization, and only to a token a person authorized. It MUST answer a
[service client](#service-clients) with `403` instead.

A caller without the authority receives `403` as before
([`SPS-CORE-018`](index.md#SPS-CORE-018)), so the answer reveals nothing to it. A service has no
person who could approve, and a `401` would only send it into a loop.

The challenge needs no further parameters. A pod may add `acr_values` or `max_age` as RFC 9470
allows. The client starts an interactive authorization, not one with `prompt=none`
([`SPS-AUTH-040`](#SPS-AUTH-040)), and sends the same request again with the token it receives.

<a id="SPS-AUTH-070"></a>
**`SPS-AUTH-070`** — An approval MUST cover exactly one change: its operation, its target and its
content, for the client and the person it was given to. A context registered after the approval is
another target, even at the same IRI.

<a id="SPS-AUTH-071"></a>
**`SPS-AUTH-071`** — The pod MUST count an approval as used once the change takes effect. It MUST
NOT accept a used approval for a later request. This includes the same request sent again.

An approval gives no authority. The pod still decides each request on the current grants
([`SPS-GRANT-002`](grants.md#SPS-GRANT-002), [`SPS-GRANT-003`](grants.md#SPS-GRANT-003)).
Submitting an approval is a consent decision, so [`SPS-AUTH-026`](#SPS-AUTH-026) applies. How the
pod shows the change and remembers the approval is its own choice. RFC 9470 covers the sign-in, not
the change. RFC 9396 authorization details are one way to bind an approval to its change.

| Case | Result |
|---|---|
| The console creates `family/trip`, and the pod requires an approval | `401` with `insufficient_user_authentication` |
| Alice approves the creation, in a dialog that asks about nothing else | The console keeps `family#manage**`. |
| Alice approved, and the console sends the same request with its new token | `201` |
| The console sends the approved request a second time | the approval is used and does not count again |
| The console creates `family/party` with the approval for `family/trip` | `401`: another target |
| The console creates `family/trip` as public with the approval for a private one | `401`: other content |
| Alice withdraws the console's `family#manage**` after she approved | `403`: the approval gives no authority |
| Alice approved deleting `family/trip`; it is deleted and re-created before the console's request | `401`: the new context is another target |
| A caller whose `manage**` does not reach `family/trip` | `403`, never this `401` |
| A service client, where the pod wants a person to approve | `403` |

## 6. Token endpoint

<a id="SPS-AUTH-027"></a>
**`SPS-AUTH-027`** — An implementation MUST serve `POST {pod}/_system/auth/token` accepting
`application/x-www-form-urlencoded`, supporting `authorization_code`, `refresh_token` and
`client_credentials`.

<a id="SPS-AUTH-028"></a>
**`SPS-AUTH-028`** — An access token MUST be a signed JWT whose issuer is the pod's base URL, and
MUST carry the authorizing subject, the client identifier, and its scope set.

<a id="SPS-AUTH-029"></a>
**`SPS-AUTH-029`** — The `scope` claim MUST carry feature scopes only. An implementation MUST NOT
place per-context grants in it — see [`SPS-GRANT-001`](grants.md#SPS-GRANT-001).

<a id="SPS-AUTH-030"></a>
**`SPS-AUTH-030`** — An implementation MUST publish its signing keys at
`GET {pod}/_system/auth/jwks.json`.

<a id="SPS-AUTH-031"></a>
**`SPS-AUTH-031`** — A `scope` parameter on a refresh exchange MAY narrow the token's feature
scopes and MUST NOT widen them.

<a id="SPS-AUTH-032"></a>
**`SPS-AUTH-032`** — An implementation MUST reject a `scope` parameter on a `client_credentials`
exchange with `invalid_scope`.

A service token cannot select a subset of the client's grants. Each request uses the client's
current server-side grants ([`SPS-GRANT-002`](grants.md#SPS-GRANT-002)).

<a id="SPS-AUTH-062"></a>
**`SPS-AUTH-062`** — An implementation MUST refuse an authorization code whose consent decision has
changed since the code was issued, counting an answer given under any URI equivalent to the one the
code carries ([`SPS-AUTH-052`](#SPS-AUTH-052)) as such a change.

A code is a request, not an authority. It stays redeemable for minutes, and the client holds its
verifier, so the window belongs to whoever answered first. Two cases show what the refusal is for.
Somebody authorizes an application, then disconnects it before the code is exchanged: without this
the code still mints the family the earlier answer allowed, for an application that now holds
nothing. Somebody authorizes an application, then consents again on narrower terms while the first
code is still unspent: a withdrawal reaches what the application *holds*, which at that moment is
nothing, and the older code then buys exactly what the newer answer withheld. The
second consent may run under another of the person's URIs, which is why the comparison is over the
person and not over the subject the code names.

Refusing only a code whose application now holds nothing is too weak for the second case — after
the reconnect it holds something again. What the code has to carry is which answer produced it.

### Feature scopes in the token response

An app asks for `public-read`. Alice grants it access to her private notes only. The app can
read those notes. The token response tells it that it received no feature scopes.

<a id="SPS-AUTH-073"></a>
**`SPS-AUTH-073`** — On a successful code exchange or refresh, the authorization server
MUST return `"scope": ""` if the access token carries no feature scope, although the
authorization request asked for one or the person approved one.

Every refresh repeats this answer while the token carries no feature scope.
[`offline_access`](#SPS-AUTH-059) concerns the connection lifetime and is not a feature scope.

[RFC 6749 §5.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.1) requires the server
to report a changed scope. [Section 3.3](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.3)
defines a list with at least one entry. The empty string is a sempods exception for this
response member alone. Request syntax and the [access token's claims](#SPS-AUTH-029) stay
the same.

| Request | Access granted | Example response member |
|---|---|---|
| `public-read` | `public-read` before publication | `"scope": "public-read"` ([SPS-AUTH-042](#SPS-AUTH-042)) |
| `public-read` | Only `notes#read` | `"scope": ""` at code exchange and on every refresh ([SPS-AUTH-073](#SPS-AUTH-073)) |
| `public-read` | `public-read` and `notes#read`; Alice later withdraws `public-read` | `"scope": ""` on every refresh after that ([SPS-AUTH-073](#SPS-AUTH-073)) |
| No `scope`, or only `offline_access` | Only `notes#read` | No `scope` member ([RFC 6749 §5.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.1)) |

### Grants in the token response

Bob's console holds `notes#read` and asks to administer the whole pod. Bob administers only `family`
and approves that. The token response tells the console what it can do now:

```json
{
  "access_token": "example-token",
  "token_type": "Bearer",
  "authorization_details": [
    {
      "type": "https://schema.sempods.org/authorization/context-access",
      "identifier": "https://example.org/alice/_system/contexts/family",
      "actions": ["manage**"]
    },
    {
      "type": "https://schema.sempods.org/authorization/context-access",
      "identifier": "https://example.org/alice/_system/contexts/notes",
      "actions": ["read"]
    }
  ]
}
```

<a id="SPS-AUTH-083"></a>
**`SPS-AUTH-083`** — An authorization server that lists the type of [`SPS-AUTH-074`](#SPS-AUTH-074)
MUST return `authorization_details` on every successful code exchange and refresh. The value MUST
name all current grants of the application for this person on this pod. It MUST have one object of
this type for each anchor. It is an empty array if there are no grants.

This includes connections that began with an ordinary consent. An application that does not know the
field ignores it ([RFC 6749 §5.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.1)). The
access token itself still contains no grant ([`SPS-GRANT-001`](grants.md#SPS-GRANT-001)).

The response describes the moment it was sent. A grant that Bob gives or withdraws later counts from
the next request on, and the next refresh reports it. The list names grants and not the contexts
they reach. A console administers the whole pod only if the list has `manage**` on the context
namespace. `manage**` on every context that exists today is less.

<a id="SPS-AUTH-084"></a>
**`SPS-AUTH-084`** — An authorization server that lists the type of [`SPS-AUTH-074`](#SPS-AUTH-074)
MUST answer `invalid_authorization_details` to a token request whose `authorization_details` ask for
more or less than the current grants the token acts with.

[RFC 9396 §6](https://www.rfc-editor.org/rfc/rfc9396.html#section-6) lets a client ask for a token
with less access. A pod cannot issue one, because it authorizes each request by the current grants
([`SPS-GRANT-002`](grants.md#SPS-GRANT-002)). A client normally leaves the parameter out here.

### Refresh tokens

<a id="SPS-AUTH-033"></a>
**`SPS-AUTH-033`** — Refresh tokens MUST be rotated. A refresh token belongs to a family seeded at
code exchange, and on detected reuse of an already-rotated token the implementation MUST revoke the
whole family.

RFC 10017 §6.3.2.3 leaves the choice between rotation and a sender-constrained token; this
specification takes rotation. A consent that widens administration also ends families
([`SPS-AUTH-082`](#SPS-AUTH-082)).

<a id="SPS-AUTH-034"></a>
**`SPS-AUTH-034`** — A refresh token MUST NOT be stored in a form from which the presented value can
be recovered.

<a id="SPS-AUTH-059"></a>
**`SPS-AUTH-059`** — An implementation MUST NOT make `offline_access` in the authorization request
a condition of issuing a refresh token.

An MCP client cannot send a scope its authorization server never advertised, and refusing it a
refresh token on that ground makes the credential the client's to ask for rather than the person's
to grant. A client that does send the scope has said what it wants, not what it gets: what the
parameter buys is a preselected control, where an implementation offers one.

`offline_access` is a sempods extension that borrows an OpenID Connect name and is requested bare.
Pairing it with `openid` asks for something the pod authorization surface does not define: it has no
`openid` scope or `id_token`, and the [`oidc`](../modules/oidc.md) module is an identity bridge that
adds neither.

<a id="SPS-AUTH-063"></a>
**`SPS-AUTH-063`** — A code exchange that seeds a refresh-token family, and anything that revokes
one, MUST each write before they check, so that whichever lands second sees the first: the exchange
seeds and then re-reads, giving up the family where the consent behind the code no longer stands or
a revocation has landed since; the revoking side persists and then sweeps.

Checking first leaves both sides able to miss each other. The exchange reads a decision the newer
one is already replacing; the revocation sweeps a family that has not been seeded yet; and the
application ends with the connection the person just declined, having satisfied
[`SPS-AUTH-062`](#SPS-AUTH-062) along the way. A forced reauthorization
([`SPS-MCP-012`](../modules/mcp.md#SPS-MCP-012)) loses the same race one turn later:
recording its challenge changes no consent decision, so an exchange that re-read only the decision
would seed after the sweep and keep the connection the review was there to end. This is
[`SPS-GRANT-018`](grants.md#SPS-GRANT-018)'s race, one step further down.

### Abuse

<a id="SPS-AUTH-037"></a>
**`SPS-AUTH-037`** — An implementation SHOULD rate-limit the token endpoint, and where it does, it
MUST key the first tier on the caller's network address rather than on a client identifier.

The order is the whole point. A client identifier arrives as a form parameter, so a caller can vary
it, and counting it first hands out a fresh budget per invented name. Which name identifies the
caller is also decided by the grant and not by what is present: `client_credentials` authenticates
the Basic credential and never reads the form field; the other grants read the form field and ignore
the header. Accepting whichever is present gives a caller two key spaces to choose from.

<a id="SPS-AUTH-038"></a>
**`SPS-AUTH-038`** — Where a request is refused for rate, the response MUST be `429` with
`Retry-After` and the OAuth error `slow_down`.

## 7. `prompt`

<a id="SPS-AUTH-039"></a>
**`SPS-AUTH-039`** — An implementation MUST interpret `prompt` per OIDC Core 1.0 §3.1.2.1. Where
the parameter is absent it MAY auto-grant on the strength of an earlier approval that still gives
the client access; where it carries `consent` it MUST NOT.

Auto-granting is what §3.1.2.1 leaves open, and the one way a pod could answer `prompt=consent`
without showing anything.

<a id="SPS-AUTH-040"></a>
**`SPS-AUTH-040`** — `prompt=none` MUST succeed only where all three hold: the pod itself remembers
the person, the client is not a `dyn:` client, and an earlier approval still gives that client
access. Otherwise the implementation MUST answer `login_required` or `consent_required`.

An approved `public-read` is such access, also without any grant
([`SPS-GRANT-014`](grants.md#SPS-GRANT-014)).

<a id="SPS-AUTH-085"></a>
**`SPS-AUTH-085`** — Where a request with `authorization_details` asks for access that the
application's grants do not cover, the pod MUST ask the person. If `prompt=none` forbids that and the
pod remembers the person, it MUST answer `consent_required`. Both hold whether or not the person can
delegate that access, and whether or not a named context is registered.

So the application cannot test, without the person noticing, what else the person may access or which
contexts exist. In these cases a `did:web:` console holds `family#manage**`, and the pod remembers
the person.

| The console names | `prompt` | Outcome |
|---|---|---|
| `manage**` on `family`, also on a new device | absent or `none` | A code without a dialog |
| `manage**` on `family/kids` | absent or `none` | A code without a dialog. The console keeps `family#manage**`. |
| `manage**` on the namespace | `none` | `consent_required`, and no grant changes. The owner and Bob, who administers only `family`, get the same answer. |
| `manage**` on the namespace | absent | The dialog, also for Bob, who has nothing more to give |
| `manage**` on `family` and `read` on `diary` | `none` | `consent_required`, whether or not `diary` exists or the person can read it |
| `manage**` on `family` | `consent` | The dialog ([`SPS-AUTH-039`](#SPS-AUTH-039)) |

A console can receive less than it asked for. The [token response](#SPS-AUTH-083) tells it which
grants it holds. If it names only those when it returns, Bob sees no dialog.

A `dyn:` client shows its dialog on every interactive request ([`SPS-AUTH-010`](#SPS-AUTH-010)).

<a id="SPS-AUTH-041"></a>
**`SPS-AUTH-041`** — `prompt=login` MUST NOT be satisfied by an existing session. The person asked
to prove themselves again, and the session is exactly what they asked to bypass.

A client SHOULD treat `login_required` and `consent_required` identically: fall back to a full
interactive authorization. The distinction is diagnostic, not actionable.

## 8. `public-read`

<a id="SPS-AUTH-042"></a>
**`SPS-AUTH-042`** — The authorization server MUST accept `scope=public-read` whether or not the
pod has public contexts.

An app without a signed-in person needs no token to read public contexts
([`SPS-GRANT-031`](grants.md#SPS-GRANT-031)). Its request with
`scope=public-read&prompt=none` fails, for example with `login_required`
([`SPS-AUTH-040`](#SPS-AUTH-040)).

Alice can approve public reading alone before she publishes her first context. Asking for
`public-read` gives the app no permission by itself. The [prompt rules](#7-prompt) govern
reuse of earlier approval. The pod checks [what is public on each read](grants.md#SPS-GRANT-020).

<a id="SPS-AUTH-043"></a>
**`SPS-AUTH-043`** — Where an identity assertion is present but invalid or expired, the
implementation MUST fail with `access_denied`.

The precedence is: invalid assertion beats invalid scope beats absent assertion. A manipulated
credential is a hard signal.

[`SPS-GRANT-014`](grants.md#SPS-GRANT-014) covers a delegation with no remaining permission.
[`SPS-AUTH-073`](#SPS-AUTH-073) covers a successful exchange after Alice approves only private access.

## 9. Identity

What a pod stores about a person, as opposed to how they signed in. How they signed in is the
[`oidc`](../modules/oidc.md) module, and it is optional; this is not.

<a id="SPS-AUTH-049"></a>
**`SPS-AUTH-049`** — A pod MUST know a person only as a WebID URI. An implementation MUST NOT store
a local user record as the identity a grant names, and MUST NOT accept a consumer's internal user
identifier in place of one.

<a id="SPS-AUTH-050"></a>
**`SPS-AUTH-050`** — Where a person is introduced by an email address, the implementation MUST derive
a deterministic identity URI from it and store that. The address itself MUST NOT become the
identity.

A deterministic derivation is what lets a pod address a person before any identity service exists,
and lets the same person keep their grants when one appears.

<a id="SPS-AUTH-051"></a>
**`SPS-AUTH-051`** — Pod ownership MUST be decided by comparing the request's subject against the
pod's recorded owner, not by a grant and not by a scope.

This is what lets a pod with no contexts acquire its first one. An owner whose authority came from a
grant would need a grant on a context that does not exist yet.

<a id="SPS-AUTH-052"></a>
**`SPS-AUTH-052`** — Where a person is known by several equivalent identity URIs, an implementation
MUST apply the equivalence when a grant is **written**, and MUST NOT apply it when one is read.

A request carries one identity URI. Resolving equivalences on the read path would put an identity
join on every authenticated request and make the answer depend on state that changed since the
grant was made.

<a id="SPS-AUTH-061"></a>
**`SPS-AUTH-061`** — An implementation that revokes a person's refresh-token families MUST reach
every equivalent identity URI it holds for them, not only the URI the request carries.

Revoking a grant is a write, so [`SPS-AUTH-052`](#SPS-AUTH-052) already covers it. A refresh-token
family is not a grant, and without this one issued under a person's other URI survives their
withdrawal — the survivor being the one nobody was looking at. The read path is untouched: this is
what a revocation covers, not how a request is answered.

<a id="SPS-AUTH-053"></a>
**`SPS-AUTH-053`** — An identity assertion MUST NOT be usable as a pod credential. An implementation
MUST consume it once, at the login callback, and MUST NOT accept it as a bearer token afterwards.

<a id="SPS-AUTH-054"></a>
**`SPS-AUTH-054`** — A pod MUST accept a browser session credential only where it issued that
credential for itself.

Stated as what the pod accepts rather than as where the browser sends it, because the browser is the
wrong place to put the boundary. A cookie is not scoped by port and only coarsely by path, so a
deployment cannot confine one to a pod's base URL, and a requirement that asked it to would forbid
ordinary cookie sessions while buying nothing: the credential still arrives, and what matters is
that the pod refuses it. Narrowing the cookie is worth doing and is an implementation's business.

A sign-in at one pod is therefore not a sign-in at another, including where both are served from the
same host. That follows from what each pod accepts, which is where it can be tested.

## 10. Discovery

A client starts with the pod's canonical base URL, for example `https://example.org/alice`.
The pod is both the protected resource and the token issuer (SPS-AUTH-028).
The MCP module instead identifies its endpoint as a separate protected resource and supplies
[endpoint-only discovery](../modules/mcp.md#discovery-and-resource-binding). Its issuer is still
the pod. The pod-local profile below continues to serve the other pod surfaces.

This section profiles [RFC 9728 §§2–7](https://www.rfc-editor.org/rfc/rfc9728.html#section-2)
for resource metadata and Bearer discovery, and
[RFC 8414 §§2–4 and 6](https://www.rfc-editor.org/rfc/rfc8414.html#section-2) for authorization
server metadata. SPS-AUTH-067/068 define the pod-local address and validation deviations.
Optional metadata fields retain their standard meanings; they add no required OAuth flow.

### Resource metadata and challenges

Bearer challenges follow [RFC 9110 §11.6.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.6.1)
and [RFC 6750 §3](https://www.rfc-editor.org/rfc/rfc6750.html#section-3), with the missing/rejected
credential rule in [SPS-CORE-015](index.md#SPS-CORE-015). RFC 6750 leaves `realm` optional;
[SPS-MCP-009](../modules/mcp.md#SPS-MCP-009) retains the MCP module's requirement to include it.

<a id="SPS-AUTH-045"></a>
**`SPS-AUTH-045`** — An implementation MUST serve RFC 9728 Protected Resource Metadata at
`GET {pod}/.well-known/oauth-protected-resource`, without authentication, carrying at least
`resource`, `authorization_servers` and `bearer_methods_supported`.

<a id="SPS-AUTH-064"></a>
**`SPS-AUTH-064`** — Every Bearer challenge from a pod's protected-resource endpoint, in core or
a module other than MCP, MUST carry `resource_metadata` equal to the absolute URL
`{pod}/.well-known/oauth-protected-resource`. MCP challenges MUST use the endpoint resource's
metadata URL specified by [SPS-MCP-009](../modules/mcp.md#SPS-MCP-009).

This covers missing credentials on protected operations and rejected credentials on public reads.
It does not turn a successful public request into a `401` (SPS-CORE-016), or change OAuth token
endpoint errors into resource challenges. For example, a write without a bearer token returns:

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer resource_metadata="https://example.org/alice/.well-known/oauth-protected-resource"
```

With a rejected token, the challenge includes `invalid_token`:

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="invalid_token", resource_metadata="https://example.org/alice/.well-known/oauth-protected-resource"
```

A change that needs the person's approval carries `insufficient_user_authentication` instead
([`SPS-AUTH-069`](#SPS-AUTH-069)).

<a id="SPS-AUTH-065"></a>
**`SPS-AUTH-065`** — The pod's resource metadata MUST set `resource` to its canonical base URL,
set `authorization_servers` to an array containing only that URL, and include `header` in
`bearer_methods_supported`.

Fetching the example's metadata URL without credentials gives `200 application/json`:

```json
{
  "resource": "https://example.org/alice",
  "authorization_servers": ["https://example.org/alice"],
  "bearer_methods_supported": ["header"]
}
```

<a id="SPS-AUTH-046"></a>
**`SPS-AUTH-046`** — Protected Resource Metadata MUST NOT enumerate the pod's public context IRIs.
A count MAY be advertised.

<a id="SPS-AUTH-047"></a>
**`SPS-AUTH-047`** — A consumer MUST tolerate members of the metadata document it does not
recognise.

### Authorization server metadata

<a id="SPS-AUTH-066"></a>
**`SPS-AUTH-066`** — An implementation MUST serve Authorization Server Metadata at
`GET {pod}/.well-known/oauth-authorization-server`, without authentication. The document MUST
set `issuer` to the canonical pod base URL and advertise the chapter's authorization, token,
registration and signing-key endpoints in `authorization_endpoint`, `token_endpoint`,
`registration_endpoint` and `jwks_uri`. It MUST explicitly list the supported response types,
grant types, token-endpoint authentication methods and PKCE methods in their RFC 8414 fields.

For Alice, the metadata URL is
`https://example.org/alice/.well-known/oauth-authorization-server`. Its `issuer` is
`https://example.org/alice`; its `token_endpoint` is `https://example.org/alice/_system/auth/token`.
The issuer identifies the pod, not its auth route. The metadata describes the flows already
required by this chapter; SPS-AUTH-048 still limits service-client advertisement.

<a id="SPS-AUTH-048"></a>
**`SPS-AUTH-048`** — Where an implementation advertises RFC 8414 Authorization Server Metadata, its
`grant_types_supported` MUST list `client_credentials` only if the implementation registers service
clients.

### Addresses and validation

<a id="SPS-AUTH-067"></a>
**`SPS-AUTH-067`** — For pod-local discovery, servers and clients MUST append
`/.well-known/oauth-protected-resource` or `/.well-known/oauth-authorization-server` to the
canonical pod base URL. This replaces the host-rooted construction in RFC 9728 §§3/3.1 and
RFC 8414 §§3/3.1, including the address mapping used by their §3.3 validation. A deployment MAY
also serve the corresponding host-rooted addresses; each MUST return the same pod's metadata.

| Pod / issuer | Required authorization metadata URL | RFC 8414 address (required with MCP) |
|---|---|---|
| `https://alice.example` | `https://alice.example/.well-known/oauth-authorization-server` | Same address |
| `https://example.org/alice` | `https://example.org/alice/.well-known/oauth-authorization-server` | `https://example.org/.well-known/oauth-authorization-server/alice` |
| `https://example.org/bob` | `https://example.org/bob/.well-known/oauth-authorization-server` | `https://example.org/.well-known/oauth-authorization-server/bob` |

The resource metadata addresses use `oauth-protected-resource` in the same positions. A path-scoped
pod can serve the required routes itself; host-rooted routes need the host's cooperation.
[SPS-MCP-034](../modules/mcp.md#SPS-MCP-034) makes the RFC 8414 address required for a pod
advertising MCP. Its endpoint-specific resource metadata is a separate document, defined by
[SPS-MCP-033](../modules/mcp.md#SPS-MCP-033).

<a id="SPS-AUTH-068"></a>
**`SPS-AUTH-068`** — A client using this pod-local profile for a surface other than MCP MUST validate
discovery against the canonical pod base URL it intended to access, not a base inferred from returned
metadata. It MUST reject a
challenge whose `resource_metadata` differs from that pod's append-form URL, resource metadata
whose `resource` or sole `authorization_servers` entry differs from that pod URL, or authorization
server metadata whose `issuer` differs from it. In RFC 9728 §3.3 validation, clients MUST use this
pod URL as the expected resource for those endpoints. This replaces endpoint-URL
comparison. A client MUST NOT use rejected metadata to start authorization or send credentials;
the standards' exact string comparison and TLS checks still apply.

The known pod identity supplies the boundary: Alice's challenge cannot redirect a client to Bob's
issuer. MCP discovery uses [SPS-MCP-035](../modules/mcp.md#SPS-MCP-035) instead; it does not require
the client to know or infer the pod base.

### Cases to check

These are contract examples, not results from a running implementation.

| Case | Expected result |
|---|---|
| Protected write without a token, on a pod without MCP | `401` with the pod metadata hint; the two public metadata GETs identify its authorization endpoints. |
| Public read without a token | Normal public response; discovery does not force an authentication challenge. |
| Public read with a rejected bearer | `401` with the same pod metadata hint; no anonymous fallback. |
| Metadata GET without credentials | `200 application/json`; no context IRIs, including public ones. Unknown fields remain tolerable. |
| Alice and Bob share an origin | Each has its own resource, issuer and metadata URLs as above. |
| A challenge from Alice names Bob's metadata, or Alice's document names Bob's resource/issuer | Reject discovery; do not authorize against Bob. |
| Metadata for Alice names `https://example.org/alice/_system/auth` as issuer | Reject: the issuer is the pod base, even though the auth routes live below it. |
| Host-rooted routes are unavailable for a path-scoped pod | The known-pod client uses the required pod-local addresses. This deployment cannot advertise MCP without arranging the module's host-rooted routes. |
| MCP challenge | Endpoint-specific resource metadata and standard issuer discovery apply; see the [MCP cases](../modules/mcp.md#discovery-cases). |
| Required metadata is unavailable or fails validation | Discovery has not completed; the failure supplies no authority to use another pod's metadata. |
