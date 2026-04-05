# Source Resolution

This document describes how the API decides which external source to call when local PostgreSQL does not have a matching food.

## Resolution order

### 1. Barcode lookup

If the request is a barcode:

- use `OPEN_FOOD_FACTS`
- persist locally after normalization
- return the unified internal model

Reason:

- Open Food Facts is the strongest source for public packaged-product barcode resolution in the current architecture.

### 2. Branded or industrialized search

If the search looks like a branded or industrialized product:

- try `OPEN_FOOD_FACTS`
- if relevant, keep Brazilian sources as complementary fallbacks
- keep `USDA` last

Examples:

- `doritos`
- `protein bar`
- `iogurte zero`
- `cookie chocolate`

### 3. Brazilian food or preparation

If the query looks like a Brazilian staple or preparation:

- try `TBCA`
- then `TACO`
- then `USDA`

Examples:

- `arroz branco cozido`
- `feijao carioca cozido`
- `mandioca cozida`
- `cuscuz`
- `farofa`
- `queijo minas`

### 4. Generic search without strong branded hints

If the query is generic but not clearly branded:

- try `TBCA`
- then `TACO`
- then `USDA`
- finally `OPEN_FOOD_FACTS` when useful

For generic Portuguese-first queries, the backend can translate the term internally before calling `USDA`.
This keeps the user experience in Portuguese while still allowing an international fallback.
Examples: `maca` -> `apple`, `feijao` -> `beans`, `acucar` -> `sugar`.

## Brazilian alias handling

The normalizer expands regional and common aliases so the same food can be found by different names.

Current examples:

- `mandioca`, `aipim`, `macaxeira`
- `mexerica`, `bergamota`, `tangerina`
- `abobora cabotia`, `cabotia`, `kabocha`
- `pao frances`, `pao de sal`, `cacetinho`
- `queijo minas`, `queijo minas frescal`
- `acai`

## Conflict resolution between sources

When multiple sources point to the same food:

- deduplicate by source identity, barcode and normalized business keys
- prefer the higher `source_priority`
- prefer the higher `confidence_score` when priorities are tied
- keep non-preferred sources attached in `food_sources`
- only backfill missing fields from lower-priority sources

This means a Brazilian source can remain preferred even if a later USDA import matches the same normalized food.

## Why IBGE/POF is not active yet

The architecture is ready for another source, but this phase did not add a production-grade IBGE/POF connector.

Reason:

- no stable structured connector with the same implementation maturity as TBCA and TACO was added in this iteration
- documenting the gap is safer than inventing partial behavior
