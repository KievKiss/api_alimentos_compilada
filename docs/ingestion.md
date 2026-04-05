# Ingestion

## Open Food Facts

Principal fonte para produtos embalados, marcas e barcodes.

- `fetch_by_barcode()` usa `/api/v2/product/{barcode}.json`
- `search()` usa `/cgi/search.pl`
- cada item vira um `FoodIngestionPayload`
- a persistencia registra `foods`, `food_aliases`, `food_barcodes` e `food_sources`

## USDA

Fonte complementar para alimentos genericos e enriquecimento nutricional.

- usa `foods/search`
- exige `USDA_API_KEY`
- converte nutrient numbers para o schema interno de macros e micros
- persiste localmente antes de devolver resultados de fallback

## Deduplicacao

A ordem atual e:

1. `source_type + external_id`
2. barcode
3. nome normalizado + marca + porcao + categoria

## Import jobs

`import_jobs` armazena:

- origem
- status
- metricas de processamento
- logs
- `request_payload` para retry seguro

## Retry de falhas

Jobs falhos podem ser reprocessados por:

- endpoint admin `POST /admin/import/jobs/{jobId}/retry`
- script `bash scripts/retry_import_job.sh JOB_ID`
- lote `bash scripts/reprocess_failed_jobs.sh 20`
