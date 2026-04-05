# Architecture

The backend keeps a layered structure and now resolves foods with a Brazil-first strategy.

## Layers

- API routers expose public and admin endpoints.
- Services orchestrate source routing, ingestion, merge rules and retries.
- Repositories isolate SQLAlchemy query logic and persistence helpers.
- Connectors integrate with TBCA, TACO, Open Food Facts and USDA.
- Normalizers standardize names, aliases, units, barcodes and nutrient fields.
- PostgreSQL remains the source of truth for user-facing reads.

## Read path

1. Query local PostgreSQL first.
2. Search `foods`, `food_aliases` and `food_barcodes`.
3. Return immediately when a local match exists.
4. Use external fallback only when `allow_external_fallback=true`.
5. Route the query according to barcode, branded hints and Brazilian food hints.
6. Normalize external payloads into `FoodIngestionPayload`.
7. Persist locally before returning the result.

## Write path

1. Manual admin actions or import jobs create an internal ingestion payload.
2. Deduplication tries source identity, barcode and normalized business keys.
3. Merge rules decide whether the incoming source replaces, enriches or only backfills fields.
4. Records are upserted into `foods`, `food_aliases`, `food_barcodes` and `food_sources`.
5. `import_jobs` stores metrics, logs and request payload for retry.

## Source routing

`SourceRouterService` follows these rules:

- barcode: `OPEN_FOOD_FACTS`
- branded or industrialized query: `OPEN_FOOD_FACTS`, then `TBCA`, `TACO`, `USDA`
- Brazilian generic query: `TBCA`, `TACO`, `USDA`
- generic query without strong branded signal: `TBCA`, `TACO`, `USDA`, then `OPEN_FOOD_FACTS`

The router uses normalized tokens and Brazilian aliases to improve recall for terms such as:

- `mandioca`, `aipim`, `macaxeira`
- `mexerica`, `bergamota`, `tangerina`
- `pao frances`, `pao de sal`, `cacetinho`
- `cuscuz`, `farofa`, `requeijao`, `queijo minas`, `acai`

## Source metadata and trust

Every persisted food now keeps:

- `source_type`
- `source_name`
- `source_priority`
- `confidence_score`
- `food_kind`
- `serving_description`

Each linked `food_sources` row also keeps raw `source_metadata` for auditability.

Current source profiles:

- `MANUAL`: priority `120`, confidence `1.0000`
- `TBCA`: priority `110`, confidence `0.9800`
- `TACO`: priority `100`, confidence `0.9500`
- `OPEN_FOOD_FACTS`: priority `80`, confidence `0.8200`
- `USDA`: priority `60`, confidence `0.7400`

## Deduplication and merge rules

Deduplication order:

1. `source_type + external_id`
2. barcode
3. normalized business key based on name, brand, serving and category

Merge behavior:

- higher-priority sources can become the preferred root source for a food
- lower-priority sources do not blindly overwrite the preferred root fields
- lower-priority payloads mainly backfill missing fields and stay attached in `food_sources`
- all accepted source rows remain traceable through `sources[]`

## Food kinds

The API differentiates foods with `food_kind`:

- `generic`
- `culinary_preparation`
- `industrialized`
- `manual`

This helps keep Brazilian preparations distinct from branded catalog items.
