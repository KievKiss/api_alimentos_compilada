# Nutrition Food Backend

Backend de nutricao com PostgreSQL como fonte principal de leitura, arquitetura local-first e estrategia Brasil-first para alimentos e preparacoes consumidos no Brasil.

A API preserva as integracoes existentes com Open Food Facts e USDA, mas agora prioriza fontes brasileiras para busca generica:

- banco local sempre primeiro
- TBCA como principal fonte brasileira
- TACO como fonte complementar brasileira
- Open Food Facts para barcode, produtos industrializados e alimentos de marca
- USDA como fallback internacional final

## Stack

- Python 3.12
- FastAPI
- SQLAlchemy 2
- Alembic
- PostgreSQL 16
- Pytest
- httpx
- RapidFuzz
- pypdf

## Estrutura

- `backend/`: API, servicos, conectores, repositorios e schemas.
- `database/`: migrations Alembic.
- `scripts/`: setup, bootstrap, importacoes, retry, testes e startup.
- `docs/`: arquitetura, ingestao e fluxo de decisao de fontes.
- `tests/`: cobertura automatizada.

## Arquitetura de fontes

Fluxo principal:

1. toda consulta le primeiro o PostgreSQL local
2. se houver match local, a API responde sem chamar fonte externa
3. se nao houver match e `allow_external_fallback=true`, a API escolhe as fontes pela estrategia de roteamento
4. cada item externo e normalizado para um schema unificado
5. a camada de ingestao deduplica, aplica merge por prioridade/confianca e persiste localmente
6. a resposta final sempre volta a partir do modelo interno unificado

Prioridade de resolucao:

- barcode: `OPEN_FOOD_FACTS`
- busca com cara de marca ou industrializado: `OPEN_FOOD_FACTS`, depois fontes brasileiras e por fim `USDA`
- busca generica com cara de alimento/preparacao brasileira: `TBCA`, `TACO`, `USDA`
- busca generica sem sinal forte de marca: `TBCA`, `TACO`, `USDA`, com `OPEN_FOOD_FACTS` por ultimo

Perfis de fonte atualmente configurados:

- `MANUAL`: prioridade `120`, confianca `1.0000`
- `TBCA`: prioridade `110`, confianca `0.9800`
- `TACO`: prioridade `100`, confianca `0.9500`
- `OPEN_FOOD_FACTS`: prioridade `80`, confianca `0.8200`
- `USDA`: prioridade `60`, confianca `0.7400`

Campos expostos no retorno da API:

- `source_type`
- `source_name`
- `source_priority`
- `confidence_score`
- `food_kind`
- `serving_description`
- `sources[]` com rastreabilidade das origens persistidas

## Cobertura brasileira

Melhorias adicionadas para o contexto brasileiro:

- aliases regionais, por exemplo `mandioca / aipim / macaxeira`
- sinonimos como `mexerica / bergamota / tangerina`
- variantes comuns como `pao frances / pao de sal / cacetinho`
- classificacao basica entre `generic`, `culinary_preparation`, `industrialized` e `manual`
- priorizacao de itens brasileiros comuns, como `arroz branco cozido`, `feijao carioca cozido`, `mandioca cozida`, `cuscuz`, `farofa`, `requeijao`, `queijo minas` e `acai`

## Modelagem

Tabelas principais:

- `foods`
- `food_barcodes`
- `food_aliases`
- `brands`
- `categories`
- `food_sources`
- `import_jobs`
- `admin_users`

Campos novos introduzidos para rastreabilidade e merge:

- `foods.source_name`
- `foods.source_priority`
- `foods.confidence_score`
- `foods.food_kind`
- `foods.serving_description`
- `food_sources.source_name`
- `food_sources.source_priority`
- `food_sources.confidence_score`
- `food_sources.source_metadata`

Migration relevante:

- `database/migrations/versions/0003_brazilian_sources_metadata.py`

## Setup do zero dentro do container

Tudo abaixo deve ser executado dentro do `linux-root`:

```bash
cd /root/api_alimentos_compilada
bash scripts/setup.sh
```

Esse script:

- cria `.venv`
- instala dependencias
- sobe PostgreSQL local no container
- cria `nutrition_db` e `nutrition_test`
- aplica migrations
- cria admin padrao
- executa seed inicial

## Como iniciar a API

```bash
cd /root/api_alimentos_compilada
bash scripts/start_api.sh
```

Ou em uma vez:

```bash
cd /root/api_alimentos_compilada
bash scripts/start_project.sh
```

API e docs:

- Health: `http://localhost:8000/health`
- Swagger: `http://localhost:8000/docs`
- OpenAPI: `http://localhost:8000/openapi.json`

## Credenciais admin padrao

- usuario: `admin`
- senha: `admin123`

## Endpoints principais

### Publicos

- `GET /foods`
- `GET /foods/search?q=mandioca&allow_external_fallback=true`
- `GET /foods/search?q=apple&allow_external_fallback=true`
- `GET /foods/autocomplete?q=feij`
- `GET /foods/barcode/{code}`
- `GET /foods/filter`
- `GET /foods/source/{sourceType}/{externalId}`
- `GET /foods/{id}`

### Admin e importacao

- `POST /auth/login`
- `POST /admin/foods`
- `PUT /admin/foods/{id}`
- `DELETE /admin/foods/{id}`
- `POST /admin/foods/{id}/barcodes`
- `DELETE /admin/foods/{id}/barcodes/{barcodeId}`
- `POST /admin/foods/{id}/aliases`
- `POST /admin/import/open-food-facts`
- `POST /admin/import/open-food-facts/batch`
- `POST /admin/import/tbca`
- `POST /admin/import/tbca/batch`
- `POST /admin/import/taco`
- `POST /admin/import/taco/batch`
- `POST /admin/import/usda`
- `POST /admin/import/usda/batch`
- `POST /admin/import/sync`
- `POST /admin/import/jobs/{jobId}/retry`
- `POST /admin/import/jobs/retry-failed`
- `GET /admin/import/jobs`
- `GET /admin/import/jobs/{id}`
- `POST /admin/fetch/open-food-facts/barcode/{code}`
- `POST /admin/fetch/open-food-facts/search`
- `POST /admin/fetch/tbca/search`
- `POST /admin/fetch/taco/search`
- `POST /admin/fetch/usda/search`

## Exemplos de uso

### 1. Login admin

```bash
curl -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}'
```

### 2. Buscar alimento brasileiro com fallback Brasil-first

```bash
curl 'http://localhost:8000/foods/search?q=mandioca%20cozida&allow_external_fallback=true'
```

Resposta esperada, resumo:

```json
{
  "success": true,
  "data": [
    {
      "name": "Mandioca cozida",
      "source_type": "tbca",
      "source_name": "TBCA",
      "source_priority": 110,
      "confidence_score": 0.98,
      "food_kind": "culinary_preparation"
    }
  ]
}
```

### 3. Buscar item brasileiro complementar pela TACO

```bash
curl 'http://localhost:8000/foods/search?q=feijao%20carioca%20cozido&allow_external_fallback=true'
```

Resposta esperada, resumo:

```json
{
  "success": true,
  "data": [
    {
      "name": "Feijao carioca cozido",
      "source_type": "taco",
      "source_name": "TACO",
      "source_priority": 100,
      "confidence_score": 0.95
    }
  ]
}
```

### 4. Buscar barcode de industrializado

```bash
curl 'http://localhost:8000/foods/barcode/7892840817916?allow_external_fallback=true'
```

Resposta esperada, resumo:

```json
{
  "success": true,
  "data": {
    "name": "Doritos Original 210 g",
    "source_type": "open_food_facts",
    "source_name": "OPEN_FOOD_FACTS",
    "food_kind": "industrialized"
  }
}
```

### 5. Fallback internacional para item nao brasileiro

```bash
curl 'http://localhost:8000/foods/search?q=apple&allow_external_fallback=true'
```

Resposta esperada, resumo:

```json
{
  "success": true,
  "data": [
    {
      "name": "Apple",
      "source_type": "usda",
      "source_name": "USDA",
      "source_priority": 60
    }
  ]
}
```

### 6. Importar TBCA por busca

```bash
curl -X POST http://localhost:8000/admin/import/tbca \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"query":"arroz branco cozido","page_size":5}'
```

### 7. Importar TACO por busca

```bash
curl -X POST http://localhost:8000/admin/import/taco \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"query":"feijao carioca cozido","page_size":5}'
```

### 8. Importar Open Food Facts por barcode

```bash
curl -X POST http://localhost:8000/admin/import/open-food-facts \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"barcode":"7892840817916"}'
```

### 9. Rodar sync combinado

```bash
curl -X POST http://localhost:8000/admin/import/sync \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{
    "brazilian_query":"arroz branco cozido",
    "open_food_facts_query":"protein bar",
    "usda_query":"apple",
    "tbca_page_size":5,
    "taco_page_size":5,
    "off_page_size":10,
    "usda_page_size":10
  }'
```

## Scripts utilitarios

- `bash scripts/migrate.sh`
- `bash scripts/seed.sh`
- `bash scripts/import_open_food_facts.sh "protein bar" 20`
- `bash scripts/import_open_food_facts.sh --barcode 7892840817916`
- `bash scripts/import_tbca.sh "mandioca cozida" 10`
- `bash scripts/import_taco.sh "feijao carioca cozido" 10`
- `bash scripts/import_usda.sh "apple" 20`
- `bash scripts/sync.sh "arroz branco cozido" "protein bar" "apple" 5 5 10 10`
- `bash scripts/retry_import_job.sh 12`
- `bash scripts/reprocess_failed_jobs.sh 20`
- `bash scripts/run_tests.sh`

## Testes automatizados

Cobertura adicionada para:

- busca de alimento brasileiro
- prioridade de fonte brasileira sobre fonte internacional
- fallback para USDA quando TBCA/TACO nao retornam resultado
- barcode via Open Food Facts
- deduplicacao entre fontes
- aliases brasileiros e regionalismos
- retry de import jobs

## Limites tecnicos e legais documentados

### TBCA

- o conector usa a busca publica e as paginas de detalhe do site oficial da TBCA
- o uso precisa respeitar os termos e a atribuicao da fonte
- o proprio metadata persistido registra observacao de licenca para auditoria

### TACO

- o conector atual parseia o PDF oficial publicado pela UNICAMP
- a cobertura e boa para alimentos tradicionais, mas depende da estrutura textual extraida do PDF
- a reproducao deve sempre citar a fonte oficial

### IBGE/POF

- nao foi incorporado nesta fase
- motivo: nao foi adicionada uma fonte estruturada estavel o suficiente para connector automatico com o mesmo nivel de confiabilidade de TBCA/TACO
- a arquitetura ficou pronta para receber um novo `SourceType` no futuro sem quebrar os contratos atuais

## Documentacao complementar

- `docs/architecture.md`
- `docs/ingestion.md`
- `docs/source-resolution.md`

## Validacao local

Fluxo de validacao recomendado dentro do container:

```bash
cd /root/api_alimentos_compilada
bash scripts/setup.sh
bash scripts/run_tests.sh
bash scripts/start_api.sh
```
