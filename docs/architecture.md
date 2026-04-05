# Architecture

The backend follows a layered structure:

- API routers expose public and admin endpoints.
- Services orchestrate domain rules, ingestion, fallback and deduplication.
- Repositories isolate query logic and persistence helpers.
- Connectors integrate with Open Food Facts and USDA.
- Normalizers standardize names, aliases, units and barcodes before persistence.
- PostgreSQL is the source of truth for user-facing reads.

Read path:

1. Query local PostgreSQL first.
2. Return immediately when a local match exists.
3. Use external fallback only when enabled and relevant.
4. Persist normalized data locally before returning fallback results.

Write path:

1. Manual admin actions or import jobs generate an internal ingestion payload.
2. Deduplication tries source identity, barcode and normalized business keys.
3. Records are upserted into foods, aliases, barcodes and source tracking.
