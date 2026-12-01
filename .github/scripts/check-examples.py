#!/usr/bin/env python3
"""Run the worked examples under `examples/` through ACP's own resolution algorithm.

The informative scenarios combine current-contract references, proposed behavior and deliberate
counterexamples. A passing run checks the supplied policy/request/expected-grant fixtures; it
establishes neither normative adoption nor HTTP behavior or implementation conformance. The guide
at docs/guides/acp-fixtures.md states the model assumptions and source boundaries.

## What an example is

A scenario file is Markdown with fenced `turtle` blocks carrying a kind in the info string:

    ```turtle acr        an authorization graph; one per resource it controls
    ```turtle context    one attempted access
    ```turtle grant      the access modes that attempt must be granted
    ```turtle aside      shown for context, parsed but not evaluated

Each `context` pairs with the next `grant` below it. A `context` names its `acp:target`, and the
`acr` whose `acp:resource` is that target is the one evaluated. A `grant` block holding only a
comment means nothing is granted — which is a normal outcome and not an error.

Blocks are parsed with a fixed prefix preamble so a reader is not made to scroll past `@prefix`
lines they already know. Each block gets its own base IRI, so `<#owner>` in one block never
collides with `<#owner>` in another.

## Why the algorithm is transcribed rather than imported

`resolve()` transcribes ACP §6.1 through §6.5. The fixture composition and OAuth-style mode ceiling
are applied outside that evaluator; they are model assumptions, not operators supplied by ACP or
a verified sempods implementation. The runner's guards enforce the selected fixture profile.

So a matcher carrying only an attribute ACP does not define — an illustrative principal set, say — is
**not satisfied** here, because ACP's rule is that a matcher with none of its four attributes is
never satisfied. That is the correct answer for a foreign engine, and where an example depends on
such an attribute the difference is reported rather than hidden: it is the portability boundary,
and seeing it is the reason to run this.

## Misspellings are errors, unknown vocabularies are extensions

A fixture that quietly does nothing is worse than no fixture, because the green run is believed. So
this runner distinguishes two things that look alike. A term from a namespace it knows — `acp:` for
the vocabulary, `acl:` for the modes — that is not a term of that namespace is a **typo**, and it
fails: `acp:agents` on a matcher leaves that matcher unsatisfiable, and a scenario expecting no grant
would otherwise pass for entirely the wrong reason. A term from a namespace it does not know is an
**extension**, and it is reported rather than refused, because that is the portability boundary and
seeing it is the point.

This applies to every predicate in an authorization graph rather than to matchers alone — misspelling
`acp:apply` leaves the policy set empty, which reads as a correct refusal — and to the values as
well: `acp:OwnerAgents` would otherwise pass as an ordinary agent IRI that happens to match nobody.

Two rules about the files keep this a checker rather than a Markdown parser: a fixture fence starts
at column zero with exactly three backticks and outside any container, an examples file holds no HTML
comment, and a citation is an inline link. These restrictions keep rendered and executed fixture blocks aligned.

The same reasoning covers the shapes around them: a block whose kind it cannot read, two access
control resources claiming one target **and one decision kind**, an access control resource nothing
asks about, a policy nothing applies, and an empty run are all failures, because each is a way for
coverage to disappear while the check stays green.

The decision kind is part of that: policy is keyed by the pair — which decision, and which IRI —
because a subject IRI and a context IRI can be the same string, so two access control resources for
one IRI are legitimate exactly when they are two different decisions.

Those guards can rot the same way, so `--self-test` holds each one to a fixture it must reject.

Usage:

    .github/scripts/check-examples.py             # every scenario under examples/
    .github/scripts/check-examples.py examples/10-one-context.md
    .github/scripts/check-examples.py --self-test # the guards still reject what they are for
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from rdflib import Graph, Literal, URIRef
except ImportError:  # pragma: no cover - the message is the whole point
    sys.exit(
        "check-examples.py needs rdflib to parse the scenarios.\n\n"
        "    python3 -m pip install rdflib==7.6.0 pyparsing==3.3.2\n\n"
        "See examples/README.md for installation and .github/workflows/examples.yml\n"
        "for the dependency pins and their rationale."
    )

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
INDEX = ROOT / "requirements.json"

ACP = "http://www.w3.org/ns/solid/acp#"
ACL = "http://www.w3.org/ns/auth/acl#"

PREAMBLE = f"@prefix acp: <{ACP}> .\n@prefix acl: <{ACL}> .\n"

# `aside` is Turtle a scenario shows without the runner evaluating it — an identity authority's
# membership facts, say, which are not ACP and which no ACP engine has any business resolving. It is
# still parsed, so a malformed one fails; it simply takes no part in a case.
#
# `policy` is one artifact several access control resources reference. Each block otherwise parses
# alone, so a scenario showing two resources under one policy would have to write the policy twice —
# and a green run would then prove two policies that agree, which is the claim's opposite. A policy
# block is merged into every acr graph in the file, so deleting it breaks both cases at once.
#
# `decision` is one request put to *several* access control resources at once, paired with the modes
# the pod grants for it. Each half is still resolved by the plain ACP engine below; what the block
# adds is sempods' composition — both must allow — applied to the answers rather than inside them.
# That rule is the load-bearing claim of the whole model and ACP has no operator for it, so leaving
# it as prose meant a scenario could keep its central sentence while the sentence became false.
#
# `acr-context` and `acr-resource` are the same block, qualified. The lookup key for policy is the
# pair — which decision, and which IRI — and not the IRI alone, because the two dimensions are
# independent: a statement may be *about* a context, so a subject IRI and a context IRI can be the
# same string with two separate decisions on it. Plain `acr` is the unqualified form, for the files
# where only one decision is in play.
# `acr-delegation` is the ceiling: how much of a person's authority an application received. It is
# named rather than inferred, because its target is the principal and a perfectly ordinary resource
# decision can be about the requester's own WebID too.
#
# `holds` is the fixture saying what the pod knows and no policy records: which context a subject'"'"'s
# statements are in. Nothing derives it — SPS-CRUD-011 makes subject and context independent on
# purpose — so a composed decision could otherwise pair a protected subject with an unrelated public
# context, expect a read, and certify one that never met the sandbox.
#
# `registered` supplies a snapshot of a service client's current server-side grants (SPS-GRANT-002).
# No ACR carries them. For a service request, they replace the ceiling and context decision.
# Without the block the runner would apply the formula for a person.
KINDS = ("acr-context", "acr-resource", "acr-delegation", "acr", "policy", "context", "decision",
         "grant", "holds", "registered", "aside")
# SPS-AUTH-017 asks for two things, and one of them is a marker: a token's subject being its client
# does not make it a service token, and a request that only looks like one must not be answered as
# one. The fixture carries the class the way the token does.
SERVICE = URIRef("https://example.invalid/runner#serviceToken")
CLIENT = URIRef("https://example.invalid/runner#client")
IN = URIRef("https://example.invalid/runner#in")
GRANTS = URIRef("https://example.invalid/runner#grants")
IN_CONTEXT = URIRef("https://example.invalid/runner#inContext")
# A fixture fence starts at column zero with exactly three backticks. That is a rule about the files
# rather than about Markdown, and it is what lets this checker stay a checker: modelling CommonMark's
# containers, HTML blocks and paragraph continuation to decide whether a fence renders cost more code
# than the ACP engine, produced three rejections of correct files, and guarded a case nobody writes.
BLOCK = re.compile(
    r"^```turtle[ \t]+(" + "|".join(KINDS) + r")[ \t]*$(.*?)^```[ \t]*$", re.M | re.S
)
# Anything that could be meant as one, so a kind that is misspelled — or a fence the rule refuses —
# is reported rather than skipped.
# The container prefix includes ordered-list markers: a fence opened as `1. ```turtle` renders
# inside a list item exactly as a bullet one does, and a prefix that misses it would let a visible
# fixture be silently skipped rather than reported.
ANY_BLOCK = re.compile(r"^(?:[ \t>*+-]|\d{1,9}[.)])*(?:`{3,}|~{3,})[ \t]*turtle", re.M)
STRICT_BLOCK = re.compile(r"^```turtle", re.M)

CITATION = re.compile(r"(?<![\w-])SPS-[\w-]+|[\w-]+SPS-[\w-]+")
WELL_FORMED = re.compile(r"^SPS-[A-Z]+-\d+$")
# A markdown link whose text is exactly one requirement id, with wherever it actually goes.
# The destination stops at whitespace: what follows is CommonMark's optional title, and reading it
# as part of the fragment would reject a correctly directed citation for being annotated.
# The destination runs to whitespace or to a `)` that is not inside a balanced pair — CommonMark
# allows those — and what follows is the optional title.
# `(?<!\\)\\\\*` before the bracket: an even run of backslashes escapes itself and leaves the bracket
# active, so only an odd one makes the opener literal.
INLINE_START = re.compile(r"(?<!\\)(?:\\\\)*\[`?(SPS-[A-Z]+-\d+)`?\]\(\s*")


def inline_citations(text: str) -> list[tuple[str, str]]:
    """Every `[SPS-…](destination)`, with the destination read by counting parentheses.

    A regex cannot: CommonMark lets a destination nest them, and stopping at the first `)` reported a
    correctly directed citation as ending at its chapter.
    """
    found = []
    for match in INLINE_START.finditer(text):
        rest = text[match.end():]
        if rest.startswith("<"):
            found.append((match.group(1), rest[1:rest.index(">")] if ">" in rest else ""))
            continue
        depth, destination, escaped = 0, [], False
        for character in rest:
            if escaped:
                # A backslash escape is a literal pair: the character after it is part of the
                # destination whatever it is, including the parenthesis that would end it.
                destination.append(character)
                escaped = False
                continue
            if character == "\\":
                escaped = True
                destination.append(character)
                continue
            if character in " \t\n" or (character == ")" and depth == 0):
                break
            depth += {"(": 1, ")": -1}.get(character, 0)
            destination.append(character)
        found.append((match.group(1), "".join(destination)))
    return found
# `(?<![\\`])`: a backtick a backslash escapes opens no code span, and treating it as one removed a
# live link from the prose before the citation checks could see it.
CODE_SPAN = re.compile(r"(?<![\\`])(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
# Every backslash escape, left to right, so what survives is what CommonMark still reads as markup.
ESCAPE_PAIR = re.compile(r"\\[!-/:-@\[-`{-~]")
CODE_LABEL = re.compile(r"\[`(SPS-[A-Z]+-\d+)`\]")
REFERENCED = re.compile(r"(?<!\\)(?:\\\\)*\[`?(SPS-[A-Z]+-\d+)`?\]\[([^\]]*)\]")
# The shortcut form: `[SPS-GRANT-003]` with a definition further down and no second bracket pair.
SHORTCUT = re.compile(r"(?<!\\)(?:\\\\)*\[`?(SPS-[A-Z]+-\d+)`?\](?![\[(])")

PUBLIC_AGENT = URIRef(ACP + "PublicAgent")
AUTHENTICATED_AGENT = URIRef(ACP + "AuthenticatedAgent")
CREATOR_AGENT = URIRef(ACP + "CreatorAgent")
OWNER_AGENT = URIRef(ACP + "OwnerAgent")
PUBLIC_CLIENT = URIRef(ACP + "PublicClient")
AUTHENTICATED_CLIENT = URIRef(ACP + "AuthenticatedClient")
PUBLIC_ISSUER = URIRef(ACP + "PublicIssuer")
AUTHENTICATED_ISSUER = URIRef(ACP + "AuthenticatedIssuer")

P = {n: URIRef(ACP + n) for n in (
    "resource", "accessControl", "memberAccessControl", "apply",
    "allow", "deny", "allOf", "anyOf", "noneOf",
    "agent", "client", "issuer", "vc",
    "target", "owner", "creator", "grant",
)}

# The classes. Nothing here drives resolution — the runner reaches a matcher through acp:anyOf, not
# through its type — but a misspelled `a acp:Policyy` is still a fixture that reads as ACP and is not,
# and a reader believes the type before they trace the links.
POLICY = URIRef(ACP + "Policy")
CLASS_OF = {
    "access control resource": "AccessControlResource", "access control": "AccessControl",
    "policy": "Policy", "matcher": "Matcher",
}
ROLE_OF = {URIRef(ACP + c): name for name, c in CLASS_OF.items()}
KNOWN_CLASSES = {POLICY} | {URIRef(ACP + n) for n in (
    "AccessControlResource", "AccessControl", "Matcher", "Context", "AccessGrant",
)}

# Attributes ACP defines for a matcher. Anything else in a matcher is an extension a foreign engine
# does not know, which is worth reporting rather than ignoring.
MATCHER_ATTRIBUTES = {P["agent"], P["client"], P["issuer"], P["vc"]}

# The named individuals each matcher attribute may carry, kept apart per attribute rather than in one
# set. A value in the ACP namespace outside its attribute's set is a misspelling — `acp:OwnerAgents`
# would fall through as an ordinary agent IRI that happens not to match — and so is a correctly
# spelled individual on the wrong attribute: `acp:client acp:OwnerAgent` reads as deliberate and
# matches nothing, which is a negative case passing for a reason nobody wrote down.
KNOWN_INDIVIDUALS = {
    P["agent"]: {PUBLIC_AGENT, AUTHENTICATED_AGENT, CREATOR_AGENT, OWNER_AGENT},
    P["client"]: {PUBLIC_CLIENT, AUTHENTICATED_CLIENT},
    P["issuer"]: {PUBLIC_ISSUER, AUTHENTICATED_ISSUER},
    P["vc"]: set(),
}


@dataclass
class Context:
    """One attempted access, as ACP §3.1 describes it."""

    service: bool = False
    target: URIRef | None = None
    agent: URIRef | None = None
    client: URIRef | None = None
    issuer: URIRef | None = None
    owners: set = field(default_factory=set)
    creators: set = field(default_factory=set)
    vcs: set = field(default_factory=set)


@dataclass
class Block:
    kind: str
    body: str
    line: int


class Problem(Exception):
    """A scenario that cannot be read at all, as opposed to one whose answer is wrong."""


# --------------------------------------------------------------------------- reading a scenario

def misplaced_fixtures(text: str) -> list[str]:
    """Turtle fences the rule refuses, and fences a reader would not see.

    Three ways a fixture and its rendering can come apart, and all three are cheap once the rule
    fixes where a fixture may sit: a fence that is indented, in a container or not exactly three
    backticks; one that opens while another fence is already open, so it renders as literal text;
    and one inside an HTML comment, which renders as nothing. An examples file has no use for an
    HTML comment, so refusing them outright is simpler than tracking where they end.
    """
    problems = []
    if len(ANY_BLOCK.findall(text)) != len(STRICT_BLOCK.findall(text)):
        problems.append(
            "a turtle fence is indented, in a container, or not exactly three backticks — a fixture "
            "starts at column zero with ``` so that what renders is what runs"
        )
    opened, inside = 0, False
    for line in text.splitlines():
        # Up to three spaces still opens an HTML block; at four the line is an indented code
        # block and opens nothing, so the comment would hide no fence below it.
        if line[: len(line) - len(line.lstrip(" "))].count(" ") <= 3 and line.lstrip(" ").startswith("<!--"):
            problems.append("an HTML comment: an examples file has no use for one, and a fixture "
                            "inside it would render as nothing")
        if line.startswith("```") or line.startswith("~~~"):
            if not inside and line.startswith("```turtle"):
                opened += 1
            inside = not inside
    if opened != len(STRICT_BLOCK.findall(text)):
        problems.append("a turtle fence opens inside another fence, where it is literal text")
    return problems


def rendered_prose(text: str) -> str:
    """The text a reader sees outside fenced code, with each fence's lines blanked.

    Blanked rather than dropped, so a reported line number still means what it says. This is all the
    structure the link checks need: the fixture rule keeps fences at column zero, so a fence scanner
    of five lines replaces what a CommonMark subset used to do.
    """
    kept, inside = [], False
    for line in text.splitlines():
        fence = line.startswith("```") or line.startswith("~~~")
        # Four spaces is an indented code block, so a citation shown there is an example of the
        # syntax. A list continuation indented that far loses its check, which is the harmless
        # direction to be wrong in.
        code = line.startswith("    ") and line.strip()
        kept.append("" if inside or fence or code else line)
        inside = inside != fence
    return "\n".join(kept)



def blocks_of(text: str) -> list[Block]:
    return [
        Block(m.group(1), m.group(2), text.count("\n", 0, m.start()) + 1)
        for m in BLOCK.finditer(text)
    ]


def parse(block: Block, index: int) -> Graph:
    """Parse one block, under a base of its own so relative IRIs cannot collide across blocks."""
    graph = Graph()
    try:
        graph.parse(
            data=PREAMBLE + block.body,
            format="turtle",
            publicID=f"https://example.invalid/block/{index}",
        )
    except Exception as exc:
        raise Problem(f"line {block.line}: {block.kind} block is not valid Turtle — {exc}") from exc
    return graph


def one(graph: Graph, subject, predicate, where: str):
    """A context attribute the algorithm reads as single-valued (ACP §6.5.2 does)."""
    values = list(graph.objects(subject, predicate))
    if len(values) > 1:
        raise Problem(
            f"{where}: {predicate} carries {len(values)} values. A context graph may denote a set "
            "of accesses, but a scenario case is one access — split it into separate cases."
        )
    return values[0] if values else None


def requests_in(graph: Graph, where: str) -> set:
    """The nodes describing a request — and nothing else may be in the block.

    Selecting only what carries `acp:target` would leave a second node ignored: it renders for a
    reader, says whatever it likes, and takes no part in any case.
    """
    targeted = {s for s, _, _ in graph if (s, P["target"], None) in graph}
    for node in {s for s, _, _ in graph} - targeted:
        raise Problem(f"{where}: a node in this block carries no acp:target, so nothing reads it")
    return targeted


def read_contexts(graph: Graph, where: str, least: int) -> list[Context]:
    """Every node carrying acp:target, as the halves of one request's decision."""
    subjects = requests_in(graph, where)
    if len(subjects) < least:
        raise Problem(
            f"{where}: expected at least {least} node(s) carrying acp:target, found {len(subjects)}"
        )
    contexts = [read_one_context(graph, node, where) for node in sorted(subjects, key=str)]
    targets = [c.target for c in contexts]
    if len(set(targets)) != len(targets):
        raise Problem(f"{where}: two halves of one decision name the same target")
    # Every half is the same request, or the intersection below composes answers to different
    # questions and means nothing.
    for attribute in ("agent", "client", "issuer"):
        if len({getattr(c, attribute) for c in contexts}) != 1:
            raise Problem(f"{where}: the halves of one decision disagree about acp:{attribute}")
    # Owner and creator are server-derived per target and may legitimately differ. A presented
    # credential is not: it comes with the request, so halves disagreeing about it are two requests,
    # and intersecting their answers certifies an outcome neither of them produces.
    if len({frozenset(c.vcs) for c in contexts}) != 1:
        raise Problem(f"{where}: the halves of one decision present different acp:vc")
    # Ownership is decided against the pod's recorded owner (SPS-AUTH-051), so it is one thing and
    # the same for every target. Letting it vary would let a resource half name the requester and an
    # acp:OwnerAgent policy grant them.
    if len({frozenset(c.owners) for c in contexts}) != 1:
        raise Problem(f"{where}: the halves of one decision disagree about acp:owner")
    return contexts


def read_context(graph: Graph, where: str) -> Context:
    subjects = requests_in(graph, where)
    if len(subjects) != 1:
        raise Problem(f"{where}: expected exactly one node carrying acp:target, found {len(subjects)}")
    return read_one_context(graph, subjects.pop(), where)


# What an access context may say. `acp:allow` is spelled correctly, belongs to ACP, and confers
# nothing here — a fixture carrying it displays request data that looks like a grant.
CONTEXT_PREDICATES = {
    P[n] for n in ("target", "agent", "client", "issuer", "owner", "creator", "vc")
} | {SERVICE}


def service_marked(graph: Graph, node, where: str) -> bool:
    """Whether this request says it is a service token — `true` once, and nothing else."""
    values = list(graph.objects(node, SERVICE))
    if not values:
        return False
    # The RDF boolean only. `"true"` is a string, and accepting it would let a fixture take the
    # service path — which stands in for both the ceiling and the context decision — without
    # carrying the claim SPS-AUTH-017 asks the token to be marked with.
    if len(values) > 1 or values[0] != Literal(True):
        raise Problem(
            f"{where}: the service marker is `true` once or absent, and this says "
            + ", ".join(f'"{value}"' for value in values)
        )
    return True


def read_one_context(graph: Graph, node, where: str) -> Context:
    errors, _ = classify(graph.predicates(node, None), where, "access context")
    if errors:
        raise Problem(errors[0].split(": ", 1)[1])
    for predicate in set(graph.predicates(node, None)):
        if predicate != RDF_TYPE and predicate not in CONTEXT_PREDICATES:
            raise Problem(f"access context carries {short(predicate)}, which describes no request")
    for value in set(graph.objects(node, RDF_TYPE)):
        if value != URIRef(ACP + "Context"):
            raise Problem(f"access context is typed {short(value)}, not acp:Context")
    # SPS-AUTH-051: ownership is decided against the pod's *recorded* owner, so there is one.
    owners = set(graph.objects(node, P["owner"]))
    if len(owners) > 1:
        raise Problem(f"access context names {len(owners)} owners, and a pod records one")
    for predicate, value in graph.predicate_objects(node):
        # The service marker is a flag rather than a name — everything else here identifies
        # something, and an identity is an IRI.
        if predicate != SERVICE and not isinstance(value, URIRef):
            raise Problem(
                f"access context gives {short(predicate)} a literal, and every one of these is an IRI"
            )
    # An access context describes a request: a target, who is asking, which client and issuer. None
    # of those is ever a term ACP defines. Naming one would exploit §6.5.2's last step, which
    # compares the matcher's value to the request's agent after the named individuals have been
    # tried and does not return early — so a request claiming to *be* acp:OwnerAgent satisfies an
    # owner matcher without owning anything. That step is transcribed faithfully below; the fixture
    # that would abuse it is refused here instead.
    # `acp:target` is exempt: a resource decision may control statements about any IRI, ACP's own
    # among them. The other fields are compared to a matcher's values by equality, which is where a
    # request claiming to *be* a reserved individual would satisfy a matcher meant for somebody else.
    for predicate, value in graph.predicate_objects(node):
        if predicate not in (RDF_TYPE, P["target"]) and str(value).startswith(ACP):
            raise Problem(f"access context names {short(value)}, which describes no request")
    return Context(
        service=service_marked(graph, node, where),
        target=one(graph, node, P["target"], where),
        agent=one(graph, node, P["agent"], where),
        client=one(graph, node, P["client"], where),
        issuer=one(graph, node, P["issuer"], where),
        owners=set(graph.objects(node, P["owner"])),
        creators=set(graph.objects(node, P["creator"])),
        vcs=set(graph.objects(node, P["vc"])),
    )


def bounds_the_pair(graph: Graph, policy, principal) -> bool:
    """Whether every way of satisfying this policy names both the person and one application.

    A ceiling says *this person through this application*, so a policy naming only the application
    grants through it to anybody, and one naming only the person grants to every application acting
    as them. `acp:allOf` conjoins, so one matcher carrying a half settles that half. `acp:anyOf` is a
    choice, so every alternative has to carry it. A reserved individual names nobody:
    `acp:AuthenticatedClient` admits every application that logged in, `acp:PublicClient` the ones
    that did not.
    """
    def carries(matcher, attribute, only) -> bool:
        values = set(graph.objects(matcher, attribute))
        # Values of one attribute are alternatives, so a broad one beside a name widens rather than
        # narrows — the matcher is satisfied by everything the broad value admits.
        return bool(values) and values <= only

    def held(attribute, only) -> bool:
        if any(carries(m, attribute, only) for m in graph.objects(policy, P["allOf"])):
            return True
        alternatives = list(graph.objects(policy, P["anyOf"]))
        return bool(alternatives) and all(carries(m, attribute, only) for m in alternatives)

    named_clients = {
        v for v in graph.objects(None, P["client"])
        if isinstance(v, URIRef) and v not in (PUBLIC_CLIENT, AUTHENTICATED_CLIENT)
    }
    return held(P["agent"], {principal}) and held(P["client"], named_clients)


def read_grant(graph: Graph) -> set:
    return set(graph.objects(None, P["grant"]))


# ------------------------------------------------------------------- ACP §6, transcribed as-is

def agent_matches(value, ctx: Context) -> bool:
    if value == PUBLIC_AGENT:
        return True
    if value == AUTHENTICATED_AGENT and ctx.agent is not None:
        return True
    if value == CREATOR_AGENT and ctx.agent is not None and ctx.agent in ctx.creators:
        return True
    if value == OWNER_AGENT and ctx.agent is not None and ctx.agent in ctx.owners:
        return True
    return value == ctx.agent


def client_matches(value, ctx: Context) -> bool:
    if value == PUBLIC_CLIENT:
        return True
    if value == AUTHENTICATED_CLIENT and ctx.client is not None:
        return True
    return value == ctx.client


def issuer_matches(value, ctx: Context) -> bool:
    if value == PUBLIC_ISSUER:
        return True
    if value == AUTHENTICATED_ISSUER and ctx.issuer is not None:
        return True
    return value == ctx.issuer


def satisfied_matcher(graph: Graph, matcher, ctx: Context) -> bool:
    """ACP §6.5: at least one attribute defined, and one value of each defined attribute matching."""
    agents = set(graph.objects(matcher, P["agent"]))
    clients = set(graph.objects(matcher, P["client"]))
    issuers = set(graph.objects(matcher, P["issuer"]))
    vcs = set(graph.objects(matcher, P["vc"]))

    if not (agents or clients or issuers or vcs):
        return False
    if agents and not any(agent_matches(a, ctx) for a in agents):
        return False
    if clients and not any(client_matches(c, ctx) for c in clients):
        return False
    if issuers and not any(issuer_matches(i, ctx) for i in issuers):
        return False
    if vcs and not any(v in ctx.vcs for v in vcs):
        return False
    return True


def satisfied_policy(graph: Graph, policy, ctx: Context) -> bool:
    """ACP §6.4."""
    none_of = list(graph.objects(policy, P["noneOf"]))
    all_of = list(graph.objects(policy, P["allOf"]))
    any_of = list(graph.objects(policy, P["anyOf"]))

    for matcher in none_of:
        if satisfied_matcher(graph, matcher, ctx):
            return False
    for matcher in all_of:
        if not satisfied_matcher(graph, matcher, ctx):
            return False
    for matcher in any_of:
        if satisfied_matcher(graph, matcher, ctx):
            return True
    # No satisfied 'none of', no unsatisfied 'all of', no satisfied 'any of'.
    return len(all_of) != 0 and len(any_of) == 0


def effective_policies(graph: Graph, acr, ancestors: list = ()) -> set:
    """ACP §6.2. Ancestors stay in the signature though no scenario supplies one yet: an ancestor's
    member access controls are how ACP would carry a policy from one target to another, and that is
    a coverage choice the implementation proposal leaves open."""
    policies = set()
    for control in graph.objects(acr, P["accessControl"]):
        policies.update(graph.objects(control, P["apply"]))
    for ancestor_graph, ancestor in ancestors:
        for control in ancestor_graph.objects(ancestor, P["memberAccessControl"]):
            policies.update(ancestor_graph.objects(control, P["apply"]))
    return policies


def inspected(graph: Graph, acr, predicate) -> set:
    """The values a matcher *this* ACR can reach asks about, under one attribute.

    Reachability matters rather than the whole graph: a `policy` block is merged into every ACR in
    the file, so a shared owner matcher applied to one target would otherwise make a request against
    a different target supply request data its own policies never inspect.
    """
    values = set()
    for policy in effective_policies(graph, acr):
        for link in (P["allOf"], P["anyOf"], P["noneOf"]):
            for matcher in graph.objects(policy, link):
                values.update(graph.objects(matcher, predicate))
    return values


def resolve(graph: Graph, acr, ctx: Context) -> set:
    """ACP §6.1 and §6.3: union the allowed modes of satisfied policies, then subtract the denied."""
    allowed, denied = set(), set()
    for policy in effective_policies(graph, acr):
        if satisfied_policy(graph, policy, ctx):
            allowed.update(graph.objects(policy, P["allow"]))
            denied.update(graph.objects(policy, P["deny"]))
    return allowed - denied


# ------------------------------------------------------------------------------ extension notes

RDF_TYPE = URIRef("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")

# Everything ACP defines that may legitimately appear as a predicate in a fixture. A predicate in the
# ACP namespace outside this set is a misspelling, not a feature.
KNOWN_ACP = set(P.values()) | {URIRef(ACP + "attribute")}

# The modes WAC defines. One in the acl: namespace outside this set is a misspelling. Context
# `manage` maps to `acl:Control` alone (sempods-spec#163).
KNOWN_ACL = {URIRef(ACL + n) for n in ("Read", "Write", "Append", "Control")}

# The three the profile maps sempods' permissions onto. `acl:Append` is spelled correctly and is
# still not one of them — SPS-GRANT-006 has read, read**, write, write** and manage, and nothing
# between read and write — so a fixture using it is certifying an authority sempods cannot grant.
ACL_READ, ACL_WRITE, ACL_CONTROL = (URIRef(ACL + n) for n in ("Read", "Write", "Control"))
PROFILE_MODES = {ACL_READ, ACL_WRITE, ACL_CONTROL}


def classify(predicates, where: str, on: str) -> tuple[list[str], set]:
    """Split predicates into misspellings of a known vocabulary and terms of an unknown one."""
    errors, extensions = [], set()
    for predicate in predicates:
        if predicate == RDF_TYPE or predicate in KNOWN_ACP:
            continue
        if str(predicate).startswith(ACP):
            errors.append(f"{where}: {on} carries {short(predicate)}, which ACP does not define")
        else:
            extensions.add(predicate)
    return errors, extensions


def inspect_acr(graph: Graph, where: str) -> tuple[list[str], list[str]]:
    """Every predicate in an authorization graph, and every matcher value.

    Not only matcher nodes: misspelling `acp:apply` as `acp:applies` leaves the policy set empty, so
    a negative case would pass while the graph said nothing at all.
    """
    errors, extensions = classify(set(graph.predicates(None, None)), where, "authorization graph")
    matcher_nodes = set()
    for link in (P["allOf"], P["anyOf"], P["noneOf"]):
        matcher_nodes |= set(graph.objects(None, link))
    notes = []
    for predicate in extensions:
        # On a matcher the note is true and is the portability boundary. Anywhere else the resolver
        # simply ignores the predicate, so the same note would report a condition as fail-closed
        # while it does nothing at all — and a fixture carrying an inert condition is claiming one.
        if set(graph.subjects(predicate, None)) <= matcher_nodes:
            notes.append(
                f"{where}: uses {short(predicate)}, which ACP does not define — a conforming ACP "
                "engine leaves a matcher carrying it unsatisfied"
            )
        else:
            errors.append(
                f"{where}: {short(predicate)} is outside a matcher, where an ACP engine ignores it "
                "rather than failing closed"
            )
    for predicate in extensions:
        for value in set(graph.objects(None, predicate)):
            # A blank node names nothing, and no extension can resolve one: a set has an IRI and a
            # keyword is a literal, and this is neither. A literal is left alone deliberately — a
            # principal set takes an IRI while a relation like `contactKeyword` takes a value, and
            # the runner does not know one extension's semantics from another's.
            if not isinstance(value, (URIRef, Literal)):
                errors.append(
                    f"{where}: {short(predicate)} names a blank node, which nothing can resolve"
                )
    # The resolver below implements these, deliberately: it is an ACP engine and has to answer for
    # graphs the profile would not write. A *fixture* carrying one is a different thing — it would
    # certify an access control resource outside the model these files demonstrate.
    for predicate in (P["deny"], P["noneOf"], P["memberAccessControl"]):
        if (None, predicate, None) in graph:
            errors.append(
                f"{where}: uses {short(predicate)}, which the sempods profile excludes"
            )
    for value in set(graph.objects(None, RDF_TYPE)):
        if str(value).startswith(ACP) and value not in KNOWN_CLASSES:
            errors.append(f"{where}: types a node acp:{str(value)[len(ACP):]}, which ACP has no class for")
    for attribute, individuals in KNOWN_INDIVIDUALS.items():
        for value in set(graph.objects(None, attribute)):
            # SPS-AUTH-049: a pod knows a person only as a WebID URI. A literal on both the matcher
            # and the request compares equal to itself, so the case passes on an identity the
            # specification refuses to hold.
            if not isinstance(value, URIRef):
                errors.append(
                    f"{short(attribute)} names a literal, and an identity is an IRI "
                    f"(SPS-AUTH-049) — at {where}"
                )
                continue
            if str(value).startswith(ACP) and value not in individuals:
                errors.append(
                    f"{where}: {short(attribute)} names {short(value)}, which is not one of the "
                    "individuals ACP defines for it"
                )
    # A predicate ACP defines, on a node it does not describe. `acp:apply` written straight onto the
    # access control resource rather than beneath `acp:accessControl` is spelled correctly, reads as
    # a policy reference, and leaves the policy set empty — so a case expecting no grant stays green
    # over a graph that says nothing. Roles are read off the links, which is how ACP §6 finds them.
    #
    # A node holds a role if something links to it in that position *or* if it says so with its type.
    # The type half is not decoration: a shared `policy` block is merged into every access control
    # resource in the file, so in all but the ones that apply it nothing links to it at all.
    for link in (P["accessControl"], P["memberAccessControl"], P["apply"],
                 P["allOf"], P["anyOf"], P["noneOf"]):
        for value in set(graph.objects(None, link)):
            if isinstance(value, Literal):
                errors.append(
                    f"{where}: {short(link)} points at the literal \"{value}\" — later lookups find "
                    "no triples for it, which is the silence this runner exists to break"
                )
            elif str(value).startswith(ACP):
                # A policy or matcher is the fixture's own IRI or a blank node, never a term ACP
                # defines. `acp:apply acp:Polciy` reads as a reserved name and is a misspelling; give
                # it policy triples and role inference believes it.
                errors.append(
                    f"{where}: {short(link)} points at {short(value)}, and ACP's own terms are not "
                    "policies or matchers"
                )
            elif value not in set(graph.subjects(None, None)):
                errors.append(
                    f"{where}: {short(link)} points at {short(value)}, which the graph says nothing "
                    "about — resolution finds no modes and no attributes there"
                )

    # 2 — a predicate belonging to another kind of block
    if (None, URIRef(ACP + "attribute"), None) in graph:
        errors.append(
            f"{where}: uses acp:attribute, which is the super-property rather than an attribute — "
            "§6.5 reads the four ACP names, so a matcher carrying it is satisfied by nobody and the "
            "condition it displays is evaluated by no one"
        )
    for predicate in (P["target"], P["owner"], P["creator"], P["grant"]):
        if (None, predicate, None) in graph:
            errors.append(
                f"{where}: carries {short(predicate)}, which belongs to a context or grant block "
                "and takes no part in an authorization graph"
            )

    def typed(name: str) -> set:
        return set(graph.subjects(RDF_TYPE, URIRef(ACP + name)))

    linked = {
        "access control resource": set(graph.subjects(P["resource"], None)),
        "access control": set(graph.objects(None, P["accessControl"]))
        | set(graph.objects(None, P["memberAccessControl"])),
        "policy": set(graph.objects(None, P["apply"])),
        "matcher": set(graph.objects(None, P["allOf"]))
        | set(graph.objects(None, P["anyOf"]))
        | set(graph.objects(None, P["noneOf"])),
    }
    roles = {name: nodes | typed(CLASS_OF[name]) for name, nodes in linked.items()}

    # A class the graph knows, on a node the links put somewhere else. Typing a linked policy
    # `a acp:AccessControl` resolves and passes, because acp:apply gives it the policy role
    # regardless — so the fixture renders an ACP shape that is not one.
    reached = set().union(*linked.values())
    for node, _, value in graph.triples((None, RDF_TYPE, None)):
        if not isinstance(value, URIRef):
            errors.append(f"{where}: types a node with the literal \"{value}\", not a class")
            continue
        if not str(value).startswith(ACP):
            # `[ a ex:Condition ]` renders as a condition, is exempt from predicate classification
            # because it is an rdf:type, and is outside every ACP role — so nothing else looks at it.
            if node not in reached:
                errors.append(
                    f"{where}: {short(value)} types a node no link reaches, so ACP never sees it"
                )
            else:
                # On a node ACP does reach, the class reads as a condition and is not one: §6.5
                # looks at the four attributes, so resolution grants from those alone and the type
                # narrows nothing.
                errors.append(
                    f"{where}: {short(value)} types a node ACP reaches, where a class is not a "
                    "condition — resolution reads the attributes and ignores it"
                )
            continue
        declared = ROLE_OF.get(value)
        if declared is None:
            errors.append(
                f"{where}: types a node {short(value)}, which describes no part of an "
                "authorization graph"
            )
            continue
        for name, nodes in linked.items():
            if node in nodes and name != declared:
                errors.append(
                    f"{where}: a node the links make {name} is typed {short(value)}"
                )
    belongs = {
        P["resource"]: "access control resource",
        P["accessControl"]: "access control resource",
        P["memberAccessControl"]: "access control resource",
        P["apply"]: "access control",
        P["allow"]: "policy", P["deny"]: "policy",
        P["allOf"]: "policy", P["anyOf"]: "policy", P["noneOf"]: "policy",
        P["agent"]: "matcher", P["client"]: "matcher",
        P["issuer"]: "matcher", P["vc"]: "matcher",
    }
    for predicate, role in belongs.items():
        for subject in set(graph.subjects(predicate, None)):
            if subject not in roles[role]:
                errors.append(
                    f"{where}: {short(predicate)} is on a node that is no {role}, so nothing reaches it"
                )
    # Per policy, because a set collected across the graph lets one policy's acl:Read stand in for
    # another's missing one. ACP carries no implication of its own, so a policy saying acl:Write and
    # not acl:Read grants exactly that to any engine reading it — the profile expands when the policy
    # is written, and here is where the writing is checked.
    for policy in roles["policy"]:
        modes = set(graph.objects(policy, P["allow"]))
        # Write covers Read for every policy. Whether Control closes over Read and Write depends on
        # the block: resource management is the bundle, context `manage` is Control alone. The
        # scenario check, which knows the block's kind, enforces the bundle.
        for mode, implied in ((ACL_WRITE, {ACL_READ}),):
            missing = implied - modes if mode in modes else set()
            if missing:
                errors.append(
                    f"{where}: a policy allows {short(mode)} without "
                    + ", ".join(sorted(short(m) for m in missing))
                    + " — the profile expands when the policy is written"
                )
        # The public matcher is permitted for read and nothing else. Under acp:allOf it happens to
        # be harmless and also pointless, since it is satisfied by every request; refusing it there
        # too costs nothing and keeps the rule the one sentence the profile states.
        matchers = set(graph.objects(policy, P["allOf"])) | set(graph.objects(policy, P["anyOf"]))
        # Every reserved individual an unauthenticated request satisfies, not just the agent one:
        # a matcher carrying only acp:client acp:PublicClient is satisfied by a request with no
        # client and no agent at all, so a policy behind it grants anonymously.
        public = any(
            value in (PUBLIC_AGENT, PUBLIC_CLIENT, PUBLIC_ISSUER)
            for m in matchers
            for attribute in (P["agent"], P["client"], P["issuer"])
            for value in graph.objects(m, attribute)
        )
        if public and modes - {ACL_READ}:
            errors.append(
                f"{where}: a policy reaching acp:PublicAgent allows "
                + ", ".join(sorted(short(m) for m in modes - {ACL_READ}))
                + " — the profile permits the public matcher for read only"
            )
    # A matcher mixing an extension attribute with one of ACP's is the one construction where a
    # foreign engine answers *more*: ACP conjoins the attribute types within a matcher, and an
    # engine that cannot see the extension has one conjunct fewer to fail. The profile forbids it —
    # the conjunction goes in two matchers under acp:allOf — and here is where that is enforced.
    for link in (P["allOf"], P["anyOf"], P["noneOf"]):
        for _, _, matcher in graph.triples((None, link, None)):
            predicates = set(graph.predicates(matcher, None))
            native = predicates & MATCHER_ATTRIBUTES
            foreign = {p for p in predicates if not str(p).startswith(ACP) and p != RDF_TYPE}
            if not (predicates - {RDF_TYPE}):
                errors.append(
                    f"{where}: a matcher carries no attribute at all. ACP leaves it unsatisfied, so "
                    "a case expecting no grant keeps passing after its only condition was deleted"
                )
            if native and foreign:
                errors.append(
                    f"{where}: a matcher carries {short(sorted(native, key=str)[0])} beside "
                    f"{short(sorted(foreign, key=str)[0])} — an engine that cannot see the second "
                    "grants on the first alone, so write the conjunction as two acp:allOf matchers"
                )
    return errors, notes


def inspect_grant(graph: Graph, where: str, body: str = "#") -> list[str]:
    """A grant block states granted modes and nothing else.

    Its `rdf:type` is checked here rather than left exempt: a grant graph never reaches the class
    validation an authorization graph gets, so `a acp:AccessGrannt` would compare equal to the
    expectation and certify a misspelling in ACP's own namespace.
    """
    # "nothing granted" is an ordinary outcome several scenarios turn on, and it is written as a
    # comment. A blank block parses to the same empty graph, so without this the expectation could
    # be *missing* rather than negative and the case would pass for the wrong reason — the silent
    # green this runner exists to prevent.
    if not body.strip():
        return [f"{where}: grant block is empty. A case granting nothing says so with a comment, "
                "so an omitted expectation is not mistaken for a negative one"]
    errors = [
        f"{where}: grant block carries {short(predicate)}, not acp:grant"
        for predicate in set(graph.predicates(None, None))
        if predicate not in (P["grant"], RDF_TYPE)
    ]
    errors += [
        f"{where}: a node in this grant block carries no acp:grant, so it says nothing"
        for subject in set(graph.subjects(None, None))
        if (subject, P["grant"], None) not in graph
    ]
    return errors + [
        f"{where}: grant block is typed {short(value)}, not acp:AccessGrant"
        for value in set(graph.objects(None, RDF_TYPE))
        if value != URIRef(ACP + "AccessGrant")
    ]


def inspect_modes(terms, where: str, on: str, notes: list | None = None) -> list[str]:
    """A mode in the acl: namespace that WAC does not define is a typo; one WAC defines and the
    fixture profile does not is outside these scenarios' selected mode mapping."""
    errors = []
    notes = notes if notes is not None else []
    for term in terms:
        # Before anything about namespaces: `acp:allow "acl:Read"` looks right, reads as a mode, and
        # is a string. Used the same way in the policy and the expectation it compares equal to
        # itself, so the case passes over a graph that grants nothing.
        if not isinstance(term, URIRef):
            shown = f'"{term}"' if isinstance(term, Literal) else "a blank node"
            errors.append(f"{where}: {on} names {shown}, and a mode is an IRI")
            continue
        if str(term).startswith(ACP):
            # `acp:Raed` reads as a reserved name; used in the policy and the expectation alike it
            # compares equal to itself. ACP defines no access modes at all (§5.2).
            errors.append(f"{where}: {on} names {short(term)}, and ACP defines no access modes")
            continue
        if not str(term).startswith(ACL):
            # Not a typo and not a mode this profile knows — the sempods context term will look like
            # this once it is named, so it is reported rather than refused.
            notes.append(
                f"{where}: {on} names {short(term)}, which is neither an ACL mode nor one the "
                "sempods profile has named yet"
            )
            continue
        if term not in KNOWN_ACL:
            errors.append(f"{where}: {on} names {short(term)}, which is not an ACL access mode")
        elif term not in PROFILE_MODES:
            errors.append(
                f"{where}: {on} names {short(term)}, which sempods has no permission for — "
                "SPS-GRANT-006 has read, read**, write, write** and manage, and nothing between "
                "read and write"
            )
    return errors


# ------------------------------------------------------------------------------------ the check

def short(term) -> str:
    text = str(term)
    for prefix, short_form in ((ACP, "acp:"), (ACL, "acl:")):
        if text.startswith(prefix):
            return short_form + text[len(prefix):]
    return f"<{text}>"


def check_scenario(path: Path, ids: set[str]) -> tuple[list[str], list[str]]:
    failures: list[str] = []
    notes: list[str] = []
    text = path.read_text(encoding="utf-8")
    # A path outside the repository is legitimate — a scenario can be checked from anywhere while
    # it is being written — so fall back to the path itself rather than failing to name it.
    rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path

    # A link showing one requirement and ending at another passes both checks that exist: the text
    # names a real id, and the anchor resolves. Only the pair is wrong, and only a reader sees it.
    # Links and reference definitions are Markdown, so only what Markdown renders is one: a
    # definition inside a code fence is inert text, and taking it as the first definition would
    # excuse the real one below it.
    prose = rendered_prose(text)
    # This repository writes a citation as [`SPS-…`](…), with the backticks *inside* the label, so
    # the label is unwrapped before code spans are blanked — otherwise the check would have nothing
    # to look at in the only style the files use. A whole link inside a code span stays an example.
    prose = CODE_LABEL.sub(r"[\1]", prose)
    # A backslash escape is two characters, and only an *odd* run before a backtick escapes it —
    # `\\` is an escaped backslash and the backtick after it still opens a span. Neutralising every
    # escape pair first is what makes the lookbehind on CODE_SPAN read parity rather than adjacency.
    prose = ESCAPE_PAIR.sub("\u0000\u0000", prose)
    prose = CODE_SPAN.sub(lambda m: " " * len(m.group(0)), prose)

    # A citation is an inline link. Reference-style links are refused rather than resolved: no file
    # here uses one, and deciding which definition a label resolves to needs the paragraph and block
    # structure that the fixture rule exists to avoid modelling.
    for form in (REFERENCED, SHORTCUT):
        for shown in (m if isinstance(m, str) else m[0] for m in form.findall(prose)):
            failures.append(
                f"{rel}: {shown} is cited as a reference-style link — write it inline, "
                "[SPS-…](chapter#SPS-…), so the destination is beside what it claims"
            )
    for shown, destination in inline_citations(prose):
        anchor = destination.partition("#")[2]
        if anchor != shown:
            failures.append(
                f"{rel}: a link showing {shown} ends at "
                + (f"#{anchor}" if anchor else "the chapter rather than the requirement")
            )


    for citation in sorted(set(CITATION.findall(text))):
        if not WELL_FORMED.match(citation):
            failures.append(f"{rel}: writes {citation}, which is not the shape of a requirement id")
        elif citation not in ids:
            failures.append(f"{rel}: cites {citation}, which no chapter defines")

    found = blocks_of(text)
    # A block whose kind is misspelled matches no pattern above and would simply vanish, taking its
    # case with it while the rest of the file still passes.
    for problem in misplaced_fixtures(text):
        failures.append(f"{rel}: {problem}")
    if len(STRICT_BLOCK.findall(text)) != len(found):
        failures.append(
            f"{rel}: a fenced turtle block carries a kind that is not one of {', '.join(KINDS)}"
        )
    if not found:
        failures.append(f"{rel}: no turtle blocks — a scenario without a case proves nothing")
        return failures, notes

    try:
        # One graph, referenced from every access control resource below — the artifact itself,
        # rather than a copy per reference.
        shared = Graph()
        for index, block in enumerate(b for b in found if b.kind == "policy"):
            artifact = parse(block, 4000 + index)
            # A shared block is merged into every access control resource in the file, so an access
            # control resource smuggled into one would be registered as a decision of its own while
            # being displayed under the wrong kind.
            for name in ("AccessControlResource", "AccessControl"):
                if (None, RDF_TYPE, URIRef(ACP + name)) in artifact:
                    failures.append(
                        f"{rel} line {block.line}: a policy block types a node acp:{name}, and a "
                        "shared artifact is a policy and its matchers"
                    )
            for predicate in (P["resource"], P["accessControl"], P["memberAccessControl"]):
                if (None, predicate, None) in artifact:
                    failures.append(
                        f"{rel} line {block.line}: a policy block carries {short(predicate)}, and a "
                        "shared artifact is a policy and its matchers"
                    )
            shared += artifact
            shared_errors, shared_notes = inspect_acr(shared, f"{rel} line {block.line}")
            failures += shared_errors
            notes += shared_notes

        # {client: {context: modes}}, read from `registered` blocks.
        registered: dict = {}
        for index, block in enumerate(b for b in found if b.kind == "registered"):
            where = f"{rel} line {block.line}"
            stated = parse(block, 6000 + index)
            for predicate in set(stated.predicates(None, None)):
                if predicate not in (CLIENT, IN, GRANTS):
                    failures.append(
                        f"{where}: a registered block says {short(predicate)}, and an entry is a "
                        "client, a context and its current modes"
                    )
            for node in {sub for sub, _, _ in stated}:
                client, context = one(stated, node, CLIENT, where), one(stated, node, IN, where)
                # Storing an entry with either missing would let a service case find the client,
                # get nothing back for its context, and pass an empty expectation over a
                # registration that is not a per-context grant at all.
                if not isinstance(client, URIRef) or not isinstance(context, URIRef):
                    failures.append(
                        f"{where}: a registration names a client and a context, both as IRIs"
                    )
                    continue
                modes = set(stated.objects(node, GRANTS))
                failures += inspect_modes(modes, where, "registration", notes)
                # Service grants close like policy grants: SPS-GRANT-009
                # has write covering read, and a write-only context is a state the model forbids
                # rather than a narrower one. `acl:Control` is the service's `manage`, which a pod
                # may give it on an area of its own; it covers neither read nor write.
                for mode, implied in ((ACL_WRITE, {ACL_READ}),):
                    if mode in modes and implied - modes:
                        failures.append(
                            f"{where}: a registration grants {short(mode)} without "
                            + ", ".join(sorted(short(m) for m in implied - modes))
                        )
                if context in registered.get(client, {}):
                    failures.append(
                        f"{where}: a second registration for {short(client)} in {short(context)} — "
                        "a fixture supplies one current grant set per client and context"
                    )
                registered.setdefault(client, {})[context] = modes

        holding: dict = {}
        for index, block in enumerate(b for b in found if b.kind == "holds"):
            where = f"{rel} line {block.line}"
            stated = parse(block, 5000 + index)
            for predicate in set(stated.predicates(None, None)):
                if predicate != IN_CONTEXT:
                    failures.append(f"{where}: a holds block says {short(predicate)}, not inContext")
            for subject, _, context in stated.triples((None, IN_CONTEXT, None)):
                holding.setdefault(subject, set()).add(context)

        shared_subjects = set(shared.subjects(None, None))
        owned: set = set()
        shared_policies = shared_subjects
        by_target: dict = {}
        applied: set = set()
        for index, block in enumerate(b for b in found if b.kind.startswith("acr")):
            kind = block.kind[4:] or "unqualified"
            own, acr = parse(block, index), None
            # Adding triples to a shared policy's subject makes a private version of it for this
            # access control resource only — one edit reaching every referrer is the claim these
            # files make, and two versions that differ is that claim being false.
            for subject in set(own.subjects(None, None)) & shared_subjects:
                failures.append(
                    f"{rel} line {block.line}: says more about {short(subject)}, which a policy "
                    "block owns — a shared artifact has one version"
                )
            # Two acr blocks defining the same policy IRI privately is the drift a policy block
            # exists to prevent: the runner resolves each copy against its own graph, so the file
            # can claim one artifact while testing two that may differ.
            for subject in set(own.subjects(None, None)) & owned:
                failures.append(
                    f"{rel} line {block.line}: defines {short(subject)}, which another acr block "
                    "already defines — an artifact two of them share belongs in a policy block"
                )
            owned |= {s for s in own.subjects(None, None) if isinstance(s, URIRef)}
            graph = own + shared
            where = f"{rel} line {block.line}"
            # Walked from the access control resource rather than read off the graph: a typed but
            # unlinked acp:AccessControl carrying acp:apply would otherwise mark a shared policy
            # exercised that resolve() can never reach.
            for acr_node in set(graph.subjects(P["resource"], None)):
                for control in set(graph.objects(acr_node, P["accessControl"])) | set(
                    graph.objects(acr_node, P["memberAccessControl"])
                ):
                    applied |= set(graph.objects(control, P["apply"]))
            # Without this, a block declaring no target adds nothing to by_target and no later check
            # can see it: the file passes on its other blocks while this one is never evaluated.
            subjects = set(own.subjects(P["resource"], None)) | set(
                own.subjects(RDF_TYPE, URIRef(ACP + "AccessControlResource"))
            )
            targets = set(own.objects(None, P["resource"]))
            # Both counts, because either alone lets the other slip: a second, targetless access
            # control resource beside a correct one leaves `targets` at exactly one, and everything
            # it applies is never resolved.
            for target in targets:
                if not isinstance(target, URIRef):
                    failures.append(
                        f"{where}: acp:resource carries the literal \"{target}\", and a target is an IRI"
                    )
            if len(subjects) != 1 or len(targets) != 1:
                failures.append(
                    f"{where}: an acr block holds {len(subjects)} access control resource(s) and "
                    f"{len(targets)} target(s), and the profile makes one canonical for one"
                )
            for acr, _, target in graph.triples((None, P["resource"], None)):  # noqa: B020
                kinds = {k for k, _, _ in by_target.get(target, ())}
                # Two decisions on one IRI are the context one and the resource one. An unqualified
                # block beside a qualified one would make a third, and modes_for() would intersect
                # all of them — a fixture outside the documented composition model.
                if kinds and ("unqualified" in kinds) != (kind == "unqualified"):
                    failures.append(
                        f"{where}: {short(target)} is claimed by both a qualified and an "
                        "unqualified acr, and the pair is context and resource"
                    )
                if any(k == kind for k, _, _ in by_target.get(target, ())):
                    # Silently replacing the first mapping would leave its policies never evaluated.
                    # Two decisions on one IRI are legitimate; two of the same kind are not.
                    failures.append(f"{where}: a second {kind} acr claims {short(target)}")
                by_target.setdefault(target, []).append((kind, graph, acr))
            acr_errors, acr_notes = inspect_acr(graph, where)
            failures += acr_errors
            notes += acr_notes
            if acr is None:
                # The shape failure above says why. Walking from an access control resource that is
                # not there would raise instead of reporting it, and take the other scenarios with
                # it — a crash in the checker is the loudest possible way to check nothing.
                continue
            # This access control resource's own policies, not the graph's: a shared policy is
            # merged into every one of them, so a graph-wide sweep would blame this decision for a
            # mode only some other decision applies.
            applies = set()
            for control in set(graph.objects(acr, P["accessControl"])) | set(
                graph.objects(acr, P["memberAccessControl"])
            ):
                applies |= set(graph.objects(control, P["apply"]))
            modes = {m for policy in applies
                     for link in (P["allow"], P["deny"])
                     for m in graph.objects(policy, link)}
            # A ceiling speaks about a pair — this person through this application. Read off the
            # shape rather than probed: a probe answers for the one request it describes, so a
            # policy requiring an issuer the probe omits would pass while the real request grants to
            # every client. It has to be unsatisfiable without a named application, whatever else a
            # request carries.
            # An applied policy exists to allow something. One that allows nothing is satisfied or
            # not to no effect, so a case expecting no grant passes without saying why — and in the
            # scenario that turns on an unfinished grant, it stops being about the missing matcher.
            for policy in applies:
                if not set(graph.objects(policy, P["allow"])):
                    failures.append(
                        f"{where}: {short(policy)} is applied and allows nothing, so nothing it "
                        "says can be what the case tests"
                    )
            if kind == "delegation" and acr is not None:
                principal = one(own, acr, P["resource"], where)
                for policy in applies:
                    if not bounds_the_pair(graph, policy, principal):
                        failures.append(
                            f"{where}: a delegation policy has a path that grants without naming "
                            "both " + short(principal) + " and one application — a ceiling is a pair"
                        )
            failures += inspect_modes(modes, where, "policy", notes)
            # `acl:Control` means two things here, so the block has to say which. On a context it
            # is `manage`: administration alone, covering neither read nor write (SPS-GRANT-009).
            # On a resource it is the management bundle, which the profile writes with Read and
            # Write. A ceiling may carry the bundle too: bounding an application's *resource*
            # management means spelling out what resource management is.
            if ACL_CONTROL in modes and kind not in ("context", "resource", "delegation"):
                failures.append(
                    f"{where}: allows acl:Control outside an acr-context, acr-resource or "
                    "acr-delegation block, so nothing says whether it is context manage or "
                    "resource management"
                )
            # Per policy and on what it allows, like the closure in inspect_acr: another policy's
            # Read and Write, or a denied mode, says nothing about this policy's Control.
            if kind in ("resource", "delegation"):
                for policy in sorted(applies, key=str):
                    allowed = set(graph.objects(policy, P["allow"]))
                    missing = {ACL_READ, ACL_WRITE} - allowed if ACL_CONTROL in allowed else set()
                    if missing:
                        failures.append(
                            f"{where}: a policy allows acl:Control without "
                            + ", ".join(sorted(short(m) for m in missing))
                            + " — resource management is the bundle, written out when the "
                            "policy is"
                        )

        # An inline policy nothing applies is the same silence as an unapplied shared one, and it
        # sits inside a graph whose other policy can carry every case in the file.
        for kind, graph, acr in [e for entries in by_target.values() for e in entries]:
            reachable = set()
            for control in set(graph.objects(acr, P["accessControl"])) | set(
                graph.objects(acr, P["memberAccessControl"])
            ):
                reachable |= set(graph.objects(control, P["apply"]))
            candidates = set(graph.objects(None, P["apply"])) | set(graph.subjects(RDF_TYPE, POLICY))
            for policy in sorted(candidates - reachable, key=str):
                # Reachability is per graph. `applied` is the whole file, and letting it excuse an
                # inline policy would mean another block naming the same absolute IRI suppresses
                # this one — whose own triples resolution never reads. Only a policy that came from
                # a shared block is genuinely covered elsewhere.
                if policy not in shared_policies:
                    failures.append(f"{rel}: nothing applies {short(policy)}")
            # The same silence one level further down: a typed matcher no policy links to renders
            # as a condition and takes no part in any case.
            linked = set()
            for link in (P["allOf"], P["anyOf"], P["noneOf"]):
                linked |= set(graph.objects(None, link))
            for matcher in sorted(set(graph.subjects(RDF_TYPE, URIRef(ACP + "Matcher"))) - linked,
                                  key=str):
                failures.append(f"{rel}: no policy references {short(matcher)}")
            controls = set(graph.objects(acr, P["accessControl"])) | set(
                graph.objects(acr, P["memberAccessControl"])
            )
            for control in sorted(
                set(graph.subjects(RDF_TYPE, URIRef(ACP + "AccessControl"))) - controls, key=str
            ):
                failures.append(f"{rel}: no access control resource holds {short(control)}")

        if not by_target:
            failures.append(f"{rel}: no acr block declares acp:resource")
            return failures, notes

        # Parsed for well-formedness and then set aside: a malformed one still fails.
        for index, block in enumerate(b for b in found if b.kind == "aside"):
            parse(block, 3000 + index)

        pending = None
        cases = 0
        exercised: set = set()

        def reachable_anonymously(graph: Graph, acr, target) -> bool:
            """Whether an unauthenticated request gets anything here.

            Asked by resolving rather than by looking for a public token: a matcher combining
            `acp:PublicAgent` with `acp:AuthenticatedClient` carries one and is satisfied by nobody
            anonymous, and treating it as a public branch would refuse a fixture that is fine.
            """
            return bool(resolve(graph, acr, Context(target=target)))

        def modes_for(ctx: Context, where: str, composed: bool = False) -> set | None:
            if ctx.target not in by_target:
                failures.append(f"{where}: no acr controls {short(ctx.target)}")
                return None
            # Every decision keyed to this IRI, intersected: where a subject is also a context, both
            # apply to the one request and the finer one can only subtract.
            entries = by_target[ctx.target]
            # Both apply when the request *is* about this IRI — the subject-equals-context case,
            # written as a lone context block. As one half of a decision about something else, the
            # half means the context decision or the resource decision and cannot say which, so the
            # runner refuses rather than narrowing by an unrelated policy.
            if len(entries) > 1 and composed:
                failures.append(
                    f"{where}: {short(ctx.target)} carries two decisions, so a half of a larger "
                    "decision cannot say which of them it means"
                )
                return None
            if len(entries) > 1 and not composed:
                # Subject and context are independent, so "the context of the same name" is an
                # assumption rather than a fact: the statement could sit in a context the caller
                # cannot read while this answered from the one whose IRI happens to match.
                if ctx.target not in holding.get(ctx.target, set()):
                    failures.append(
                        f"{where}: {short(ctx.target)} carries two decisions, so a holds block has "
                        "to say which context the statement is in"
                    )
                    return None
            answers = []
            for kind, graph, acr in entries:
                exercised.add((kind, ctx.target))
                # A pod always knows its owner (SPS-AUTH-051). Leaving it out of a case whose
                # policies ask about one makes the matcher fail on an empty set, so a denial passes
                # that the pod would not have produced.
                if not ctx.owners and OWNER_AGENT in inspected(graph, acr, P["agent"]):
                    failures.append(
                        f"{where}: a policy here asks about acp:OwnerAgent and the request names no "
                        "acp:owner, so the matcher fails on a fact the pod would have supplied"
                    )
                    return None
                # The same shape for the issuer, which the request carries rather than the pod:
                # every access token is a signed JWT naming its issuer (SPS-AUTH-028), so an
                # authenticated case whose policies ask about one and whose request omits it
                # certifies a denial the pod would not produce. An anonymous request has no issuer
                # and is left alone.
                if ctx.agent is not None and ctx.agent != PUBLIC_AGENT and ctx.issuer is None \
                        and inspected(graph, acr, P["issuer"]):
                    failures.append(
                        f"{where}: a policy here asks about acp:issuer and this authenticated "
                        "request names none, so the matcher fails on a fact the token would carry"
                    )
                    return None
                answers.append(resolve(graph, acr, ctx))
            return set.intersection(*answers)
        for offset, block in enumerate(found):
            if block.kind in ("context", "decision"):
                if pending is not None:
                    failures.append(
                        f"{rel} line {pending.line}: {pending.kind} block has no grant block after it"
                    )
                pending = block
            elif block.kind == "grant":
                if pending is None:
                    failures.append(f"{rel} line {block.line}: grant block with no context block before it")
                    continue
                where = f"{rel} line {pending.line}"
                # A `context` block holding two nodes would be silently composed like a `decision`,
                # which is a different claim: the expectation would match an intersection nobody
                # wrote. So the two kinds are read with different arities.
                halves = (read_contexts(parse(pending, 1000 + offset), where, least=2)
                          if pending.kind == "decision"
                          else [read_context(parse(pending, 1000 + offset), where)])
                # 4 — a composed decision has the dimensions the model has: the context every pod
                # decides, at most one finer decision on the resource, at most one ceiling. Two
                # context halves would compose decisions no single statement is subject to, and a
                # composition without one would skip the sandbox every pod enforces.
                # 3 — and the ceiling bounds the principal it names, so its half is about them.
                dimensions: list = []
                composed = len(halves) > 1
                for half in halves:
                    for k, _, _ in by_target.get(half.target, ()):
                        dimensions.append(k)
                        if k == "delegation" and half.target != half.agent:
                            failures.append(
                                f"{where}: a delegation half targets {short(half.target)} while the "
                                f"request is {short(half.agent)} — a ceiling bounds the principal "
                                "it names"
                            )
                bounds = "delegation" in dimensions
                if composed:
                    for kind_name, allowed in (("context", 1), ("resource", 1), ("delegation", 1),
                                               ("unqualified", 0)):
                        if dimensions.count(kind_name) > allowed:
                            failures.append(
                                f"{where}: composes {dimensions.count(kind_name)} {kind_name} "
                                f"decisions, and the model has at most {allowed}"
                            )
                    if "context" not in dimensions:
                        failures.append(
                            f"{where}: composes no context decision, and every access passes the "
                            "context it is in first"
                        )
                    # The context half has to be the one holding the subject, and only the fixture
                    # can say which that is.
                    contexts = {c.target for c in halves
                                if any(k == "context" for k, _, _ in by_target.get(c.target, ()))}
                    for half in halves:
                        if not any(k == "resource" for k, _, _ in by_target.get(half.target, ())):
                            continue
                        if not holding.get(half.target):
                            failures.append(
                                f"{where}: no holds block says which context "
                                f"{short(half.target)} is in, so the context half is unchecked"
                            )
                        elif not (holding[half.target] & contexts):
                            failures.append(
                                f"{where}: composes {short(half.target)} with a context that does "
                                "not hold it"
                            )
                answers = [modes_for(ctx, where, composed=composed) for ctx in halves]
                if any(a is None for a in answers):
                    pending = None
                    continue
                # SPS-AUTH-017: for a service token there is no person and the subject *is* the
                # client. This fixture's current service grants replace both the ceiling and the
                # context decision; the person formula would evaluate a different authority.
                service = any(c.service for c in halves)
                # A lone `context` block is one evaluation and says so. A `decision` claims the
                # whole answer, and the formula intersects the delegated ceiling into it — so a
                # composed case naming an application without one skips a half.
                if composed and not service and any(c.client for c in halves) \
                        and "delegation" not in dimensions:
                    failures.append(
                        f"{where}: names an application and composes no delegation ceiling, which "
                        "the authenticated formula intersects in"
                    )
                if service and not all(c.service for c in halves):
                    failures.append(f"{where}: some halves are a service request and some are not")
                if service and {c.agent for c in halves} != {c.client for c in halves}:
                    failures.append(
                        f"{where}: a service token's subject is its client (SPS-AUTH-017), and "
                        "these disagree"
                    )
                if service:
                    if "delegation" in dimensions:
                        failures.append(
                            f"{where}: a service request composes a delegation ceiling, and there "
                            "is none — nobody delegated to a client that is its own subject"
                        )
                        pending = None
                        continue
                    holder = registered.get(next(iter({c.agent for c in halves})))
                    if holder is None:
                        failures.append(
                            f"{where}: the subject is its own client, so this is a service token — "
                            "a registered block has to supply the service's current grants"
                        )
                        pending = None
                        continue
                    # `acr` unqualified is the documented form where one decision is in play, and
                    # a service scenario may well have only one. Ignoring it would answer from an
                    # empty registration lookup and pass an empty expectation.
                    contexts = {c.target for c in halves
                                if any(k in ("context", "unqualified")
                                       for k, _, _ in by_target.get(c.target, ()))}
                    answers = [holder.get(context, set()) for context in contexts] + [
                        answer for half, answer in zip(halves, answers)
                        if any(k == "resource" for k, _, _ in by_target.get(half.target, ()))
                    ]
                authenticated = set.intersection(*answers) if answers else set()
                # The fixture formula: the ceiling bounds authenticated authority, and
                # the public branch is added to whatever that produced. Public authority comes from
                # nobody's grant, so nothing anybody was granted takes it away — a request that
                # presents a token keeps what an anonymous one would have had.
                narrowing = [
                    resolve(graph, acr, Context(target=half.target))
                    for half in halves
                    for k, graph, acr in by_target.get(half.target, ())
                    if k != "delegation"
                ]
                public = {ACL_READ} if narrowing and all(
                    ACL_READ in answer for answer in narrowing
                ) else set()
                got = authenticated | public
                # sempods' rule, and deliberately here rather than in the engine: each answer above
                # is what any ACP engine produces, and the intersection is what the pod does with
                # them. A union would let a resource policy widen what a context refused.
                grant_graph = parse(block, 2000 + offset)
                failures += inspect_grant(grant_graph, f"{rel} line {block.line}", block.body)
                want = read_grant(grant_graph)
                failures += inspect_modes(want, f"{rel} line {block.line}", "grant", notes)
                if got != want:
                    failures.append(
                        f"{where}: expected {{{', '.join(sorted(short(m) for m in want)) or '—'}}}, "
                        f"got {{{', '.join(sorted(short(m) for m in got)) or '—'}}}"
                    )
                cases += 1
                pending = None
        if pending is not None:
            failures.append(
                f"{rel} line {pending.line}: {pending.kind} block has no grant block after it"
            )
        if cases == 0:
            failures.append(f"{rel}: no context/grant pair")
        # An access control resource nothing asks about is prose, not a case: it could say anything
        # and the file would still pass.
        declared = {(kind, target) for target, entries in by_target.items() for kind, _, _ in entries}
        for kind, target in sorted(declared - exercised, key=str):
            failures.append(
                f"{rel}: nothing asks about {short(target)}, so its {kind} acr is never evaluated"
            )
        # A shared policy nothing applies is the same silence one level up.
        for policy in sorted(set(shared.subjects(RDF_TYPE, POLICY)) - applied, key=str):
            failures.append(f"{rel}: no acr applies {short(policy)}")
    except Problem as problem:
        failures.append(f"{rel}: {problem}")

    return failures, notes


# ------------------------------------------------------------------------------------- self-test
#
# Every check above exists because a fixture could be wrong in that particular way and still pass.
# A check that stops firing brings the silence back without failing anything, so each one is held
# to a case it must reject. The fixtures live here rather than under `examples/`, where the default
# glob would pick them up and the regular run would break on purpose.

SOUND = """
```turtle acr
[ a acp:AccessControlResource ;
  acp:resource <https://a.example/c> ;
  acp:accessControl [ acp:apply <#p> ] ] .
<#p> a acp:Policy ; acp:allow acl:Read ;
     acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .
```
```turtle context
[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .
```
```turtle grant
[] acp:grant acl:Read .
```
"""

# Each: what is broken, the substitution that breaks it, and the wording that must name it. The last
# two resolve to the expected grant regardless — the fall-through is the whole point of checking.
BROKEN = [
    ("a turtle fence opened inside an ordered list, which renders but was skipped",
     ("```turtle grant", "1. ```turtle grant"), "starts at column zero"),
    ("an HTML comment indented far enough to still open an HTML block",
     ("```turtle grant", " <!-- hidden\n```turtle grant"), "an HTML comment"),
    ("a service marker written as a string rather than the RDF boolean",
     ("acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .",
      "acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ;\n"
      '  <https://example.invalid/runner#serviceToken> "true" ] .'),
     "service marker is `true` once or absent"),
    ("a matcher whose only condition was deleted, leaving it typed and empty",
     ("[ a acp:Matcher ; acp:agent <https://b.example/#me> ]", "[ a acp:Matcher ]"),
     "carries no attribute at all"),
    ("a grant block left blank rather than saying nothing is granted",
     ("[] acp:grant acl:Read .", ""), "grant block is empty"),
    ("a policy asking about an issuer the request does not carry",
     ("acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .",
      "acp:anyOf [ a acp:Matcher ; acp:issuer <https://idp.example/> ] ."),
     "asks about acp:issuer"),
    ("a misspelled predicate on the access control resource",
     ("acp:accessControl [", "acp:accessControls ["), "acp:accessControls"),
    ("a misspelled predicate inside a policy",
     ("acp:anyOf [", "acp:anyOfs ["), "acp:anyOfs"),
    ("a turtle block whose kind is misspelled",
     ("```turtle grant", "```turtle grants"), "kind that is not one of"),
    ("a misspelled ACP individual, which would pass as an ordinary IRI",
     ("<https://b.example/#me>", "acp:OwnerAgents"), "acp:OwnerAgents"),
    ("a misspelled predicate in a grant block",
     ("[] acp:grant acl:Read .", "[] acp:grants acl:Read ."), "not acp:grant"),
    ("an access control resource nothing asks about",
     ("acp:resource <https://a.example/c> ;",
      "acp:resource <https://a.example/c>, <https://a.example/unused> ;"), "never evaluated"),
    ("a misspelled ACP class",
     ("a acp:Policy ;", "a acp:Policyy ;"), "no class for"),
    ("a shared policy no access control resource applies",
     ("```turtle context", "```turtle policy\n<https://a.example/spare> a acp:Policy ; "
      "acp:allow acl:Read .\n```\n```turtle context"), "no acr applies"),
    ("a known predicate on a node that is no policy",
     ("acp:accessControl [ acp:apply <#p> ] ] .", "acp:apply <#p> ] .")," is no access control"),
    ("an acr block declaring no target at all",
     ("```turtle context", "```turtle acr\n<#stray> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n```turtle context"),
     "access control resource(s) and 0 target(s)"),
    ("a second, targetless access control resource beside a correct one",
     ("acp:accessControl [ acp:apply <#p> ] ] .",
      "acp:accessControl [ acp:apply <#p> ] ] .\n"
      "[ a acp:AccessControlResource ; acp:accessControl [ acp:apply <#q> ] ] .\n"
      "<#q> a acp:Policy ; acp:allow acl:Read ;\n"
      "     acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] ."),
     "2 access control resource(s) and 1 target(s)"),
    # Not that an indented block is refused — it is valid Markdown and now valid here. What must
    # fail is its *content*, which is only possible if the block was seen at all: were fences still
    # anchored at column one, this would report a context with no grant instead.
    ("a literal where an access mode belongs",
     ("acp:allow acl:Read ;", 'acp:allow "acl:Read" ;'), "and a mode is an IRI"),
    ("a construct the sempods profile excludes",
     ("acp:allow acl:Read ;", "acp:allow acl:Read ; acp:noneOf [ a acp:Matcher ; "
      "acp:agent <https://m.example/#me> ] ;"), "the sempods profile excludes"),
    ("a requirement identifier that validates through its valid prefix",
     ("```turtle acr", "Cites SPS-GRANT-003x.\n\n```turtle acr"),
     "not the shape of a requirement id"),
    ("a context block holding two attempts, which would be composed like a decision",
     ("[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .",
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n"
      "[ acp:target <https://a.example/d> ; acp:agent <https://b.example/#me> ] ."),
     "exactly one node carrying acp:target"),
    ("a reserved individual on an attribute it does not belong to",
     ("acp:agent <https://b.example/#me> ]", "acp:agent acp:PublicClient ]"),
     "not one of the individuals ACP defines for it"),
    ("a mode WAC defines that the sempods profile does not",
     ("acp:allow acl:Read ;", "acp:allow acl:Append ;"), "no permission for"),
    ("a policy stating acl:Write without the acl:Read the profile expands it to",
     ("acp:allow acl:Read ;", "acp:allow acl:Write ;"), "expands when the policy is written"),
    ("anonymous write, which the profile does not permit",
     ("acp:allow acl:Read ;\n     acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .",
      "acp:allow acl:Read, acl:Write ;\n"
      "     acp:anyOf [ a acp:Matcher ; acp:agent acp:PublicAgent ] ."),
     "public matcher for read only"),
    ("a literal where an authorization target belongs",
     ("acp:resource <https://a.example/c> ;", 'acp:resource "https://a.example/c" ;'),
     "and a target is an IRI"),
    ("halves of a decision presenting different credentials",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr\n[ a acp:AccessControlResource ; acp:resource <https://a.example/d> ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ;\n"
      "  acp:vc <https://a.example/vc1> ] .\n"
      "[ acp:target <https://a.example/d> ; acp:agent <https://b.example/#me> ;\n"
      "  acp:vc <https://a.example/vc2> ] .\n```"),
     "present different acp:vc"),
    ("a blank node where an access mode belongs",
     ("acp:allow acl:Read ;", "acp:allow [ ] ;"), "a blank node, and a mode is an IRI"),
    ("a misspelled class on a grant block",
     ("[] acp:grant acl:Read .", "[] a acp:AccessGrannt ; acp:grant acl:Read ."),
     "not acp:AccessGrant"),
    ("a shared policy reached only from an access control nothing links to",
     ("```turtle context", "```turtle policy\n<https://a.example/spare> a acp:Policy ; "
      "acp:allow acl:Read .\n[ a acp:AccessControl ; acp:apply <https://a.example/spare> ] .\n```\n"
      "```turtle context"), "no acr applies"),
    ("two decisions of the same kind on one IRI",
     ("```turtle context", "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/c> ] .\n```\n```turtle context"),
     "a second unqualified acr claims"),
    ("an inline policy no access control resource applies",
     ("<#p> a acp:Policy ;", "<#spare> a acp:Policy ; acp:allow acl:Read ;\n"
      "     acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n"
      "<#p> a acp:Policy ;"), "nothing applies"),
    ("a misplaced known predicate on an access context",
     ("acp:agent <https://b.example/#me> ] .\n```\n```turtle grant",
      "acp:agent <https://b.example/#me> ; acp:allow acl:Write ] .\n```\n```turtle grant"),
     "which describes no request"),
    ("a misspelled class on an access context",
     ("[ acp:target <https://a.example/c>", "[ a acp:Contexxt ; acp:target <https://a.example/c>"),
     "not acp:Context"),
    ("an extension predicate outside a matcher, where it is inert rather than fail-closed",
     ("<#p> a acp:Policy ;", "<#p> a acp:Policy ; <https://a.example/ns/when> \"always\" ;"),
     "outside a matcher"),
    ("one IRI claimed by a qualified and an unqualified acr",
     ("```turtle context", "```turtle acr-resource\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/c> ] .\n```\n```turtle context"),
     "qualified and an unqualified acr"),
    ("a second node in a context block that no case reads",
     ("[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .",
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n"
      "[ a acp:Context ] ."), "carries no acp:target"),
    ("a literal identity, which SPS-AUTH-049 refuses",
     ("acp:agent <https://b.example/#me> ]", 'acp:agent "bob" ]'),
     "an identity is an IRI"),
    ("a requirement identifier trailing punctuation the token class once stopped at",
     ("```turtle acr", "Cites SPS-GRANT-003_bad.\n\n```turtle acr"),
     "not the shape of a requirement id"),
    ("an untyped policy applied by an access control nothing links to",
     ("```turtle context", "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ;\n"
      "  acp:accessControl [ acp:apply <#reached> ] ] .\n"
      "<#reached> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n"
      "[ a acp:AccessControl ; acp:apply <#stray> ] .\n"
      "<#stray> acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle context"), "nothing applies"),
    ("a half of a larger decision naming an IRI that carries two decisions",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-context\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ] .\n```\n"
      "```turtle acr-resource\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n"
      "[ acp:target <https://a.example/d> ; acp:agent <https://b.example/#me> ] .\n```"),
     "cannot say which of them it means"),
    ("a structural link pointing at a literal",
     ("acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ]", 'acp:anyOf "matcher"'),
     "points at the literal"),
    ("a request predicate inside an authorization graph",
     ("acp:resource <https://a.example/c> ;",
      "acp:resource <https://a.example/c> ; acp:owner <https://o.example/#me> ;"),
     "belongs to a context or grant block"),
    ("a typed matcher no policy references",
     ("<#p> a acp:Policy ;", "<#stray> a acp:Matcher ; acp:agent <https://b.example/#me> .\n"
      "<#p> a acp:Policy ;"), "no policy references"),
    ("a class disagreeing with the role the links give the node",
     ("<#p> a acp:Policy ;", "<#p> a acp:AccessControl ;"), "is typed acp:AccessControl"),
    ("an unapplied inline policy whose IRI another block applies",
     ("```turtle context", "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ;\n"
      "  acp:accessControl [ acp:apply <https://a.example/shared> ] ] .\n"
      "<https://a.example/shared> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/e> ] .\n"
      "<https://a.example/shared> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle context"), "nothing applies"),
    ("a structural link pointing at a term ACP defines",
     ("acp:apply <#p> ]", "acp:apply acp:Polciy ]"), "ACP's own terms are not"),
    ("a citation whose link ends at a different requirement",
     ("```turtle acr", "See [SPS-GRANT-003](../spec/core/grants.md#SPS-GRANT-009).\n\n```turtle acr"),
     "ends at #SPS-GRANT-009"),
    ("a closing fence of the other fence character, which does not close the block",
     ("```turtle grant\n[] acp:grant acl:Read .\n```", "```turtle grant\n# nothing\n~~~"),
     "kind that is not one of"),
    ("an ACP term used as an access mode",
     ("acp:allow acl:Read ;", "acp:allow acp:Raed ;"), "ACP defines no access modes"),
    ("a structural link to a node the graph says nothing about",
     ("acp:apply <#p> ]", "acp:apply <#missing> ]"), "says nothing about"),
    ("an access control no access control resource holds",
     ("<#p> a acp:Policy ;", "[ a acp:AccessControl ] .\n<#p> a acp:Policy ;"),
     "no access control resource holds"),
    ("a requirement link that stops at the chapter",
     ("```turtle acr", "See [SPS-GRANT-003](../spec/core/grants.md).\n\n```turtle acr"),
     "the chapter rather than the requirement"),
    ("halves of a decision disagreeing about the pod owner",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr\n[ a acp:AccessControlResource ; acp:resource <https://a.example/d> ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ;\n"
      "  acp:owner <https://o.example/#me> ] .\n"
      "[ acp:target <https://a.example/d> ; acp:agent <https://b.example/#me> ;\n"
      "  acp:owner <https://b.example/#me> ] .\n```"),
     "disagree about acp:owner"),
    ("a foreign class on a node no link reaches",
     ("<#p> a acp:Policy ;", "[ a <https://a.example/ns/Condition> ] .\n<#p> a acp:Policy ;"),
     "types a node no link reaches"),
    ("two owners in a standalone context case",
     ("acp:agent <https://b.example/#me> ] .\n```\n```turtle grant",
      "acp:agent <https://b.example/#me> ;\n  acp:owner <https://o.example/#me>, "
      "<https://p.example/#me> ] .\n```\n```turtle grant"),
     "and a pod records one"),
    ("an access control resource smuggled into a policy block",
     ("```turtle context", "```turtle policy\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ;\n"
      "  acp:accessControl [ acp:apply <https://a.example/q> ] ] .\n"
      "<https://a.example/q> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle context"), "a shared artifact is a policy and its matchers"),
    ("a class assertion smuggled into a policy block",
     ("```turtle context", "```turtle policy\n[ a acp:AccessControlResource ] .\n```\n```turtle context"),
     "a shared artifact is a policy and its matchers"),
    ("anonymous write through the public *client*",
     ("acp:allow acl:Read ;\n     acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .",
      "acp:allow acl:Read, acl:Write ;\n"
      "     acp:anyOf [ a acp:Matcher ; acp:client acp:PublicClient ] ."),
     "public matcher for read only"),
    ("an acr block adding triples to a shared policy",
     ("```turtle context", "```turtle policy\n<https://a.example/shared> a acp:Policy ;\n"
      "  acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ;\n"
      "  acp:accessControl [ acp:apply <https://a.example/shared> ] ] .\n"
      "<https://a.example/shared> acp:allow acl:Write .\n```\n"
      "```turtle context"), "a shared artifact has one version"),
    ("resource management without the whole bundle",
     ("```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/c> ;\n"
      "  acp:accessControl [ acp:apply <#p> ] ] .\n"
      "<#p> a acp:Policy ; acp:allow acl:Read ;",
      "```turtle acr-resource\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/c> ;\n"
      "  acp:accessControl [ acp:apply <#p> ] ] .\n"
      "<#p> a acp:Policy ; acp:allow acl:Read, acl:Control ;"),
     "a policy allows acl:Control without acl:Write"),
    ("an access control smuggled into a policy block",
     ("```turtle context", "```turtle policy\n[ a acp:AccessControl ; acp:apply "
      "<https://a.example/q> ] .\n<https://a.example/q> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle context"), "a shared artifact is a policy and its matchers"),
    ("a composed decision claiming the ceiling removes public access",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/open> ;\n"
      "  acp:accessControl [ acp:apply <#pub> ] ] .\n"
      "<#pub> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent acp:PublicAgent ] .\n```\n"
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://b.example/#me> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:client <did:web:app.example> ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/open> ; acp:agent <https://b.example/#me> ] .\n"
      "[ acp:target <https://b.example/#me> ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle grant\n# nothing\n```"),
     "expected {—}, got {acl:Read}"),
    ("a composed decision with no context half",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-resource\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n"
      "[ acp:target <https://a.example/d> ; acp:agent <https://b.example/#me> ] .\n```"),
     "composes no context decision"),
    ("a delegation half naming somebody other than the requester",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-context\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/ctx> ] .\n```\n"
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://alice.example/#me> ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/ctx> ; acp:agent <https://b.example/#me> ] .\n"
      "[ acp:target <https://alice.example/#me> ; acp:agent <https://b.example/#me> ] .\n```"),
     "a ceiling bounds the principal it names"),
    ("a literal where a class assertion belongs",
     ("<#p> a acp:Policy ;", '<#p> a "Policy" ;'), "not a class"),
    ("a requirement id with a word character stuck to its front",
     ("```turtle acr", "See XSPS-GRANT-003.\n\n```turtle acr"),
     "not the shape of a requirement id"),
    ("an acr block typed but carrying no target",
     ("```turtle acr", "```turtle acr\n[ a acp:AccessControlResource ] .\n```\n```turtle acr"),
     "0 target(s)"),
    # `<!DOCTYPE html>` would close on its own line, so the declaration is left open on purpose.
    ("acp:attribute, the super-property, used as an attribute",
     ("acp:agent <https://b.example/#me> ]", "acp:attribute <https://b.example/#me> ]"),
     "the super-property rather than an attribute"),
    ("a grant block node that carries no acp:grant",
     ("[] acp:grant acl:Read .", "[] acp:grant acl:Read .\n[ a acp:AccessGrant ] ."),
     "carries no acp:grant, so it says nothing"),
    ("a ceiling naming no client, so every application acting as the person has it",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://b.example/#me> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```"),
     "and one application — a ceiling is a pair"),
    ("a ceiling open to every authenticated application",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://b.example/#me> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:allOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] ,\n"
      "            [ a acp:Matcher ; acp:client acp:AuthenticatedClient ] .\n```\n"
      "```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```"),
     "and one application — a ceiling is a pair"),
    ("a ceiling whose alternatives do not all name an application",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://b.example/#me> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ;\n"
      "              acp:issuer <https://issuer.example> ] ,\n"
      "            [ a acp:Matcher ; acp:client <did:web:app.example> ] .\n```\n"
      "```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```"),
     "and one application — a ceiling is a pair"),
    ("a ceiling naming an application and every authenticated one beside it",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://b.example/#me> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:allOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] ,\n"
      "            [ a acp:Matcher ; acp:client <did:web:app.example>, acp:AuthenticatedClient ] .\n```\n"
      "```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```"),
     "and one application — a ceiling is a pair"),
    ("a ceiling naming an application but not the person it bounds",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://b.example/#me> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:allOf [ a acp:Matcher ; acp:client <did:web:app.example> ] .\n```\n"
      "```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```"),
     "a ceiling is a pair"),
    ("a foreign class on a node ACP reaches, which reads as a condition",
     ("acp:anyOf [ a acp:Matcher ;", "acp:anyOf [ a acp:Matcher, <https://a.example/ns/Employees> ;"),
     "where a class is not a condition"),
    ("an applied policy that allows nothing",
     ("<#p> a acp:Policy ; acp:allow acl:Read ;", "<#p> a acp:Policy ;"),
     "allows nothing, so nothing it says"),
    ("a misdirected citation in the code-formatted style",
     ("```turtle acr",
      "See [`SPS-GRANT-003`](../spec/core/grants.md#SPS-GRANT-009).\n\n```turtle acr"),
     "ends at #SPS-GRANT-009"),
    ("one policy IRI defined privately by two acr blocks",
     ("```turtle context", "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/d> ;\n"
      "  acp:accessControl [ acp:apply <https://a.example/shared> ] ] .\n"
      "<https://a.example/shared> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/e> ;\n"
      "  acp:accessControl [ acp:apply <https://a.example/shared> ] ] .\n"
      "<https://a.example/shared> a acp:Policy ; acp:allow acl:Read, acl:Write ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle context"), "already defines"),
    ("a service request with no registration to answer it",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-context\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/ctx> ;\n"
      "  acp:accessControl [ acp:apply <#any> ] ] .\n"
      "<#any> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:anyOf [ a acp:Matcher ; acp:client <did:web:svc.example> ] .\n```\n"
      "```turtle holds\n<https://a.example/c> <https://example.invalid/runner#inContext> "
      "<https://a.example/ctx> .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/ctx> ; acp:agent <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#serviceToken> true ;\n"
      "  acp:client <did:web:svc.example> ] .\n"
      "[ acp:target <https://a.example/c> ; acp:agent <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#serviceToken> true ;\n"
      "  acp:client <did:web:svc.example> ] .\n```"),
     "a registered block has to supply the service's current grants"),
    ("a registration granting write without read",
     ("```turtle context", "```turtle registered\n"
      "[ <https://example.invalid/runner#client> <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#in> <https://a.example/c> ;\n"
      "  <https://example.invalid/runner#grants> acl:Write ] .\n```\n"
      "```turtle context"),
     "a registration grants acl:Write without"),
    ("a service request composing a ceiling that cannot exist",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-context\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/ctx> ] .\n```\n"
      "```turtle acr-delegation\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <did:web:svc.example> ;\n"
      "  acp:accessControl [ acp:apply <#ceil> ] ] .\n"
      "<#ceil> a acp:Policy ; acp:allow acl:Read ;\n"
      "  acp:allOf [ a acp:Matcher ; acp:agent <did:web:svc.example> ] ,\n"
      "            [ a acp:Matcher ; acp:client <did:web:svc.example> ] .\n```\n"
      "```turtle registered\n[ <https://example.invalid/runner#client> <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#in> <https://a.example/ctx> ;\n"
      "  <https://example.invalid/runner#grants> acl:Read ] .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/ctx> ; acp:agent <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#serviceToken> true ;\n"
      "  acp:client <did:web:svc.example> ] .\n"
      "[ acp:target <did:web:svc.example> ; acp:agent <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#serviceToken> true ;\n"
      "  acp:client <did:web:svc.example> ] .\n```"),
     "composes a delegation ceiling, and there is none"),
    ("an owner matcher judged against a request that names no owner",
     ("acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ]",
      "acp:anyOf [ a acp:Matcher ; acp:agent acp:OwnerAgent ]"),
     "the matcher fails on a fact the pod would have supplied"),
    ("two registrations for one client and context",
     ("```turtle context", "```turtle registered\n"
      "[ <https://example.invalid/runner#client> <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#in> <https://a.example/c> ;\n"
      "  <https://example.invalid/runner#grants> acl:Read ] .\n```\n"
      "```turtle registered\n"
      "[ <https://example.invalid/runner#client> <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#in> <https://a.example/c> ;\n"
      "  <https://example.invalid/runner#grants> acl:Read, acl:Write ] .\n```\n"
      "```turtle context"), "a fixture supplies one current grant set per client and context"),
    ("resource management whose Read and Write sit in another policy",
     ("```turtle acr\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/c> ;\n"
      "  acp:accessControl [ acp:apply <#p> ] ] .\n"
      "<#p> a acp:Policy ; acp:allow acl:Read ;",
      "```turtle acr-resource\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/c> ;\n"
      "  acp:accessControl [ acp:apply <#p>, <#q> ] ] .\n"
      "<#q> a acp:Policy ; acp:allow acl:Read, acl:Write ;\n"
      "     acp:anyOf [ a acp:Matcher ; acp:agent <https://c.example/#me> ] .\n"
      "<#p> a acp:Policy ; acp:allow acl:Control ;"),
     "a policy allows acl:Control without acl:Read, acl:Write"),
    ("acl:Control in a block that does not say whether it is a context or a resource",
     ("acp:allow acl:Read ;", "acp:allow acl:Read, acl:Control ;"),
     "allows acl:Control outside an acr-context, acr-resource or acr-delegation block"),
    ("a registration naming no context",
     ("```turtle context", "```turtle registered\n"
      "[ <https://example.invalid/runner#client> <did:web:svc.example> ;\n"
      "  <https://example.invalid/runner#grants> acl:Read ] .\n```\n"
      "```turtle context"), "names a client and a context, both as IRIs"),
    ("a request marked as not being a service token",
     ("[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .",
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ;\n"
      "  <https://example.invalid/runner#serviceToken> false ] ."),
     "the service marker is `true` once or absent"),
    ("a composed decision naming an application with no ceiling to bound it",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```",
      "```turtle acr-context\n[ a acp:AccessControlResource ;\n"
      "  acp:resource <https://a.example/ctx> ] .\n```\n"
      "```turtle holds\n<https://a.example/c> <https://example.invalid/runner#inContext> "
      "<https://a.example/ctx> .\n```\n"
      "```turtle decision\n"
      "[ acp:target <https://a.example/ctx> ; acp:agent <https://b.example/#me> ;\n"
      "  acp:client <did:web:app.example> ] .\n"
      "[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ;\n"
      "  acp:client <did:web:app.example> ] .\n```"),
     "composes no delegation ceiling"),
    # The two file rules, each held to what it promises.
    ("a fixture fence indented by one space",
     ("```turtle grant\n[] acp:grant acl:Read .\n```", " ```turtle grant\n [] acp:grant acl:Read .\n ```"),
     "starts at column zero"),
    ("a fixture fence of four backticks",
     ("```turtle grant\n[] acp:grant acl:Read .\n```", "````turtle grant\n[] acp:grant acl:Read .\n````"),
     "starts at column zero"),
    ("a fixture fence inside a block quote",
     ("```turtle grant\n[] acp:grant acl:Read .\n```", "> ```turtle grant\n> [] acp:grant acl:Read .\n> ```"),
     "starts at column zero"),
    ("a fixture fence inside a list item",
     ("```turtle grant\n[] acp:grant acl:Read .\n```", "- ```turtle grant\n  [] acp:grant acl:Read .\n  ```"),
     "starts at column zero"),
    ("an HTML comment, where a fixture would render as nothing",
     ("```turtle acr", "<!-- a note -->\n\n```turtle acr"), "an HTML comment"),
    ("a fixture fence opened inside another fence",
     ("```turtle grant\n[] acp:grant acl:Read .\n```",
      "````text\n```turtle grant\n[] acp:grant acl:Read .\n```\n````"),
     "opens inside another fence"),
    ("a citation written as a reference-style link",
     ("```turtle acr", "See [SPS-GRANT-003][g].\n\n```turtle acr"), "reference-style link"),
    ("a citation written as a shortcut link",
     ("```turtle acr", "See [SPS-GRANT-003].\n\n```turtle acr"), "reference-style link"),
    ("a decision composed by union rather than intersection",
     ("```turtle context\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle grant\n[] acp:grant acl:Read .\n```",
      "```turtle acr\n[ a acp:AccessControlResource ; acp:resource <https://a.example/d> ] .\n```\n"
      "```turtle decision\n[ acp:target <https://a.example/c> ; acp:agent <https://b.example/#me> ] .\n"
      "[ acp:target <https://a.example/d> ; acp:agent <https://b.example/#me> ] .\n```\n"
      "```turtle grant\n[] acp:grant acl:Read .\n```"),
     "expected {acl:Read}"),
    ("a matcher mixing an extension with an ACP attribute, which widens the answer",
     ("acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ]",
      "acp:anyOf [ a acp:Matcher ; acp:agent <https://b.example/#me> ;\n"
      "                            <https://a.example/ns/set> <https://a.example/g> ]"),
     "two acp:allOf matchers"),
    ("a request claiming to be a reserved individual, which §6.5.2 would let through",
     ("acp:target <https://a.example/c> ; acp:agent <https://b.example/#me>",
      "acp:target <https://a.example/c> ; acp:agent acp:OwnerAgent"), "describes no request"),
]


def self_test(ids: set[str]) -> int:
    import tempfile

    problems: list[str] = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "fixture.md"

        def failures_of(text: str) -> list[str]:
            path.write_text(text, encoding="utf-8")
            return check_scenario(path, ids)[0]

        if failures_of(SOUND):
            problems.append("the sound fixture does not pass, so no rejection below proves anything")
        for description, (before, after), wording in BROKEN:
            assert before in SOUND, f"self-test fixture no longer contains {before!r}"
            # One occurrence. Replacing every one lets a second guard report the same wording and
            # keep this case green after the guard it is for has regressed.
            reported = failures_of(SOUND.replace(before, after, 1))
            if not any(wording in failure for failure in reported):
                problems.append(f"{description}: not rejected, or not named as {wording!r}")

    for problem in problems:
        print(f"FAIL self-test: {problem}")
    if problems:
        return 1
    print(f"{len(BROKEN)} way(s) of being wrong are still caught.")
    return 0


def main(argv: list[str]) -> int:
    if not INDEX.exists():
        print(f"{INDEX} is missing; run check-requirements.py --write-index first", file=sys.stderr)
        return 1
    ids = {r["id"] for r in json.loads(INDEX.read_text(encoding="utf-8"))["requirements"]}

    if argv == ["--self-test"]:
        return self_test(ids)

    paths = [Path(a).resolve() for a in argv] or sorted(EXAMPLES.rglob("*.md"))
    paths = [p for p in paths if p != EXAMPLES / "README.md"]
    if not paths:
        # A passing loop over nothing would let the required check stay green while the promised
        # coverage had been deleted — the same trap the OpenAPI job guards against.
        print("no scenarios found: examples/ holds nothing to check", file=sys.stderr)
        return 1

    failures: list[str] = []
    notes: list[str] = []
    for path in paths:
        scenario_failures, scenario_notes = check_scenario(path, ids)
        failures += scenario_failures
        notes += scenario_notes

    for note in notes:
        print(f"note: {note}")
    if failures:
        print()
        for failure in failures:
            print(f"FAIL {failure}")
        print(f"\n{len(failures)} problem(s) in {len(paths)} scenario(s).")
        return 1

    print(f"{len(paths)} scenario(s) agree with ACP's resolution algorithm.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
