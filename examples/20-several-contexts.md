# A pod with areas

Illustrative ACP encoding of current Context grants, public reads and discovery. The cited
requirements specify those behaviors; ACP policy storage is only this example's representation. See the
[fixture assumptions](../docs/guides/acp-fixtures.md).

Anna's pod has grown. Her recipes are worth publishing, her bank statements are not, and she is
planning a trip with Ben who should see the plan and edit it.

So she makes three contexts. Nothing about the model changes — **each context is decided exactly the
way the single one was**, and what she gains is something to choose between.

The current chapters describe this Context-based boundary.

## Recipes, published

```turtle acr
[
  a acp:AccessControlResource ;
  acp:resource <https://anna.example/_system/contexts/recipes> ;
  acp:accessControl [ acp:apply <#recipesPublic> ]
] .

<#recipesPublic>
  a acp:Policy ;
  acp:allow acl:Read ;
  acp:anyOf [ a acp:Matcher ; acp:agent acp:PublicAgent ] .
```

`acp:PublicAgent` matches every request, including one carrying no agent at all. The fixture represents public read authority with that matcher; sempods does not prescribe
that representation.

## Anybody at all reads a recipe

```turtle context
[
  acp:target <https://anna.example/_system/contexts/recipes> ;
  acp:owner  <https://anna.example/profile#me>
] .
```

```turtle grant
[] acp:grant acl:Read .
```

No agent in the request, and it still works. Public data is dereferenceable by anyone, which is the
property [`SPS-GRANT-031`](../spec/core/grants.md#SPS-GRANT-031) protects: anonymous is a supported
mode and not a degraded one.

## Bank statements, for nobody but Anna

```turtle acr
[
  a acp:AccessControlResource ;
  acp:resource <https://anna.example/_system/contexts/finances>
] .
```

Nothing at all. Anna reaches this the way she reaches everything — the pod gives its owner authority
without storing it ([`SPS-GRANT-011`](../spec/core/grants.md#SPS-GRANT-011)) — and there is no second
thing to say.

```turtle context
[
  acp:target <https://anna.example/_system/contexts/finances> ;
  acp:agent  <https://ben.example/profile#me> ;
  acp:owner  <https://anna.example/profile#me>
] .
```

```turtle grant
# nothing
```

Ben may read the recipes and not the statements. Two contexts, two access control resources, and no
rule anywhere says "Ben may not" — his access simply stops at the areas that mention him.

## The trip, shared for real

```turtle acr
[
  a acp:AccessControlResource ;
  acp:resource <https://anna.example/_system/contexts/trip> ;
  acp:accessControl [ acp:apply <#tripBen> ]
] .

<#tripBen>
  a acp:Policy ;
  acp:allow acl:Read, acl:Write ;
  acp:anyOf [ a acp:Matcher ; acp:agent <https://ben.example/profile#me> ] .
```

```turtle context
[
  acp:target <https://anna.example/_system/contexts/trip> ;
  acp:agent  <https://ben.example/profile#me> ;
  acp:owner  <https://anna.example/profile#me>
] .
```

```turtle grant
[] acp:grant acl:Read, acl:Write .
```

Ben reads and writes here, so the policy names both modes. Neither sempods
([`SPS-GRANT-009`](../spec/core/grants.md#SPS-GRANT-009)) nor ACP lets one stand for the other.

## Suggestions, which Ben can write and not read

Anna collects gift ideas for a party. Ben can submit one, and he cannot read what others submitted.
Writing includes replacing and deleting. So Ben can also overwrite or delete a suggestion if he
knows its IRI.

```turtle acr
[
  a acp:AccessControlResource ;
  acp:resource <https://anna.example/_system/contexts/gifts> ;
  acp:accessControl [ acp:apply <#giftsBen> ]
] .

<#giftsBen>
  a acp:Policy ;
  acp:allow acl:Write ;
  acp:anyOf [ a acp:Matcher ; acp:agent <https://ben.example/profile#me> ] .
```

```turtle context
[
  acp:target <https://anna.example/_system/contexts/gifts> ;
  acp:agent  <https://ben.example/profile#me> ;
  acp:owner  <https://anna.example/profile#me>
] .
```

```turtle grant
[] acp:grant acl:Write .
```

A write can still reveal whether something is stored. For example, `If-None-Match: *` fails if the
gift he names is already there
([Writing without reading](../spec/core/lod-crud.md#writing-without-reading)).

## What the client sees

Four areas, four answers, and the pod tells a client which is which: `GET {pod}/_system/contexts`
lists what the caller may reach and what they may write to
([`SPS-CTX-034`](../spec/core/contexts.md#SPS-CTX-034)). Ben sees `recipes`, `trip` and `gifts`, and
can write to `trip` and `gifts`. The catalogue does not list `gifts` as readable. He never learns
that `finances` exists.

Following the [discovery guidance](../spec/core/contexts.md#3-discovery), Ben's client can take
`trip`'s full IRI from the catalogue and use it as the write target in `?context=`
([`SPS-CRUD-007`](../spec/core/lod-crud.md#SPS-CRUD-007)).

Still no policy anywhere on a single recipe or a single note. Every audience Anna has lines up with an
area, so an area is all she needs.
