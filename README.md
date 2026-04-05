# Nutrition Food Backend

Backend de nutricao com PostgreSQL como fonte principal de leitura, Open Food Facts como fonte principal de ingestao para produtos embalados e USDA como fonte complementar para alimentos genericos.

## Stack

- Python 3.12
- FastAPI
- SQLAlchemy 2
- Alembic
- PostgreSQL 16
- Pytest

## Estrutura

- `backend/`: API, servicos, repositorios, conectores e schemas.
- `database/`: migrations.
- `scripts/`: setup, start, importacoes, retry e testes.
- `docs/`: arquitetura e ingestao.
- `tests/`: testes automatizados.

## Arquitetura

Fluxo principal:

1. o usuario consulta sempre o banco local
2. a API busca em `foods`, `food_aliases` e `food_barcodes`
3. se existir dado local, responde do PostgreSQL
4. se nao existir e fallback estiver habilitado, escolhe a fonte externa apropriada
5. normaliza, deduplica, persiste e so depois responde

Decisao de fonte:

- barcode: Open Food Facts
- consulta com cara de produto embalado ou marca: Open Food Facts
- consulta com cara de alimento generico: USDA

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

Indices e extensoes:

- `food_barcodes.barcode`
- `foods.normalized_name`
- `food_aliases.normalized_alias`
- `pg_trgm` para similaridade textual
- `unaccent` para busca com remocao de acentos

`import_jobs` tambem guarda `request_payload`, o que permite retry de jobs com falha.

## Como preparar do zero dentro do container

Tudo abaixo deve ser executado no `linux-root`:

```bash
cd /root/project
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
cd /root/project
bash scripts/start_api.sh
```

Ou em uma vez:

```bash
cd /root/project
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
- `GET /foods/search?q=banana`
- `GET /foods/search?q=apple&allow_external_fallback=true`
- `GET /foods/autocomplete?q=ban`
- `GET /foods/{id}`
- `GET /foods/barcode/{code}`
- `GET /foods/filter`
- `GET /foods/source/{sourceType}/{externalId}`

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
- `POST /admin/import/usda`
- `POST /admin/import/usda/batch`
- `POST /admin/import/sync`
- `POST /admin/import/jobs/{jobId}/retry`
- `POST /admin/import/jobs/retry-failed`
- `GET /admin/import/jobs`
- `GET /admin/import/jobs/{id}`
- `POST /admin/fetch/open-food-facts/barcode/{code}`
- `POST /admin/fetch/open-food-facts/search`
- `POST /admin/fetch/usda/search`

## Exemplos de uso com curl

### 1. Login admin

```bash
curl -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}'
```

### 2. Criar alimento manual

```bash
curl -X POST http://localhost:8000/admin/foods \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Banana",
    "category_name": "Fruits",
    "calories": 89,
    "protein": 1.1,
    "carbs": 22.8,
    "fat": 0.3,
    "is_generic": true,
    "is_branded": false
  }'
```

### 3. Buscar barcode local com fallback externo

```bash
curl "http://localhost:8000/foods/barcode/3017620422003?allow_external_fallback=true"
```

### 4. Buscar alimento por nome com fallback controlado

```bash
curl "http://localhost:8000/foods/search?q=apple&allow_external_fallback=true"
```

### 5. Importar Open Food Facts por busca

```bash
curl -X POST http://localhost:8000/admin/import/open-food-facts \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"query":"protein bar","page":1,"page_size":10}'
```

### 6. Importar USDA por busca

```bash
curl -X POST http://localhost:8000/admin/import/usda \
  -H 'Authorization: Bearer TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"query":"apple","page_number":1,"page_size":10}'
```

### 7. Retry de um job com falha

```bash
curl -X POST http://localhost:8000/admin/import/jobs/12/retry \
  -H 'Authorization: Bearer TOKEN'
```

## Scripts utilitarios

- `bash scripts/migrate.sh`
- `bash scripts/seed.sh`
- `bash scripts/import_open_food_facts.sh "protein bar" 20`
- `bash scripts/import_open_food_facts.sh --barcode 3017620422003`
- `bash scripts/import_open_food_facts.sh --file /root/project/docs/off_queries.txt query 20`
- `bash scripts/import_usda.sh "apple" 20`
- `bash scripts/import_usda.sh --file /root/project/docs/usda_queries.txt 20`
- `bash scripts/sync.sh "protein bar" "apple" 20 20`
- `bash scripts/retry_import_job.sh 12`
- `bash scripts/reprocess_failed_jobs.sh 20`
- `bash scripts/run_tests.sh`

## Como funciona a ingestao do Open Food Facts

- produtos e barcodes sao buscados diretamente na API do OFF
- o conector transforma a resposta externa em `FoodIngestionPayload`
- nomes, aliases, unidades e barcode sao normalizados
- o item e persistido com `food_sources` e payload bruto opcional
- proximas consultas passam a sair do banco local

## Como funciona a ingestao do USDA

- consultas usam `foods/search` com `USDA_API_KEY`
- o conector mapeia nutrient numbers para calorias, macros e micros
- itens genericos sao diferenciados de branded conforme `dataType`
- quando importado, o dado fica persistido localmente e passa a servir como cache permanente

## Como funciona a deduplicacao

Ordem atual:

1. `source_type + external_id`
2. barcode exato
3. nome normalizado + marca + porcao + categoria

Isso evita duplicatas desnecessarias sem impedir aliases e multiplos barcodes quando fizer sentido.

## Como funciona a busca local

- remocao de acentos
- normalizacao basica de singular e plural
- busca por nome e sinonimos com `LIKE` + `similarity()`
- autocomplete por prefixo
- barcode com indice dedicado

## Como funciona o fallback externo

- por padrao, a leitura continua local
- fallback publico pode ser ligado por query param ou config
- barcode usa Open Food Facts
- busca textual escolhe Open Food Facts ou USDA via heuristica simples de fonte
- quando encontra externamente, persiste antes de responder

## Ingestao inicial e sincronizacao incremental

Para iniciar uma base coerente:

```bash
bash scripts/import_open_food_facts.sh "protein bar" 50
bash scripts/import_usda.sh "apple" 50
bash scripts/sync.sh "greek yogurt" "rice" 50 50
```

Para crescer em lote usando listas de termos:

```bash
bash scripts/import_open_food_facts.sh --file /root/project/docs/off_queries.txt query 20
bash scripts/import_usda.sh --file /root/project/docs/usda_queries.txt 20
```

## Como evoluir para milhoes de registros

- mover importacao pesada para workers assincros
- particionar jobs por fonte e faixa de dados
- usar replicas de leitura quando necessario
- criar indices adicionais por categoria, marca e filtros frequentes
- separar enriquecimento bruto de payload quente
- adicionar fila e scheduler para sync incremental continuo

## Como adicionar novas fontes

1. criar um novo conector em `backend/app/connectors`
2. mapear a resposta para `FoodIngestionPayload`
3. reutilizar `IngestionService` para normalizacao, deduplicacao e persistencia
4. expor o fluxo em endpoint admin e/ou CLI

## Docker e compose

O projeto inclui `Dockerfile` e `docker-compose.yml` para empacotamento futuro, mas toda a entrega principal foi mantida dentro do Ubuntu isolado em `/root/project`, como solicitado.
