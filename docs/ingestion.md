# Ingestion

## Unified ingestion model

All sources are normalized into the same payload shape before persistence.

Main fields:

- `name`
- `normalized_name`
- `serving_description`
- `serving_size`
- `serving_unit`
- `calories`
- `protein`
- `carbs`
- `fat`
- `fiber`
- `sodium`
- optional micros when available
- `source_type`
- `source_name`
- `source_priority`
- `confidence_score`
- `food_kind`
- `source_metadata`

## TBCA

Role:

- primary Brazilian source for foods and preparations common in Brazil

Current connector behavior:

- submits public search requests to the official TBCA site
- opens the detail page for each result
- extracts nutrients from the composition table
- stores the official detail URL and license notes in `source_metadata`

Output characteristics:

- strong fit for Brazilian foods and preparations
- values centered on `Valor por 100 g` when available
- may include household measure hints in `serving_description`

## TACO

Role:

- complementary Brazilian source, especially useful for classic composition data

Current connector behavior:

- downloads the official TACO PDF
- parses `Tabela 1` into structured entries
- ranks matches with fuzzy search and token overlap
- stores parse score and reference information in `source_metadata`

Output characteristics:

- values normalized to `100 g de parte comestivel`
- good support for staple foods such as rice, beans and cassava preparations
- depends on PDF text extraction quality

## Open Food Facts

Role:

- barcode
- industrialized products
- branded foods

Current connector behavior:

- `fetch_by_barcode()` uses `/api/v2/product/{barcode}.json`
- `search()` uses `/cgi/search.pl`
- normalizes brand, categories, serving information and barcodes
- persists raw payload when enabled

## USDA

Role:

- international fallback for foods not found in Brazilian sources

Current connector behavior:

- uses `foods/search`
- requires `USDA_API_KEY`
- maps nutrient numbers into the internal schema
- persists normalized foods before returning fallback results

## Import jobs

`import_jobs` stores:

- source type
- status
- processed, created, updated, skipped and failed counters
- logs
- `request_payload` for safe retry

Retry options:

- endpoint `POST /admin/import/jobs/{jobId}/retry`
- script `bash scripts/retry_import_job.sh JOB_ID`
- batch retry `bash scripts/reprocess_failed_jobs.sh 20`

## CLI and scripts

Useful scripts:

- `bash scripts/import_tbca.sh "mandioca cozida" 10`
- `bash scripts/import_taco.sh "feijao carioca cozido" 10`
- `bash scripts/import_open_food_facts.sh --barcode 7892840817916`
- `bash scripts/import_usda.sh "apple" 20`
- `bash scripts/sync.sh "arroz branco cozido" "protein bar" "apple" 5 5 10 10`
