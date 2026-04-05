from decimal import Decimal
from types import SimpleNamespace

from backend.app.db.session import SessionLocal
from backend.app.models import ImportJobStatus, SourceType
from backend.app.schemas.imports import OpenFoodFactsBatchImportRequest, OpenFoodFactsImportRequest
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.import_service import ImportService
from backend.app.services.ingestion_service import IngestionService



def test_search_fallback_prefers_brazilian_source_and_aliases(client, mocker):
    payload = FoodIngestionPayload(
        external_id='tbca-mandioca-cozida',
        source_id='tbca-mandioca-cozida',
        source_type=SourceType.tbca,
        source_name='TBCA',
        source_priority=110,
        confidence_score=Decimal('0.9800'),
        name='Mandioca cozida',
        category_name='Tub?rculos',
        serving_description='100 g',
        serving_size=Decimal('100.00'),
        serving_unit='g',
        calories=Decimal('125.00'),
        carbs=Decimal('30.10'),
        fiber=Decimal('1.60'),
        is_generic=True,
        aliases=['Aipim cozido', 'Macaxeira cozida'],
    )
    mocker.patch('backend.app.connectors.tbca.TBCAConnector.search', return_value=[payload])
    mocker.patch('backend.app.connectors.taco.TACOConnector.search', return_value=[])

    response = client.get('/foods/search', params={'q': 'aipim cozido', 'allow_external_fallback': True})
    assert response.status_code == 200
    data = response.json()['data']
    assert data
    first = data[0]
    assert first['source_type'] == 'tbca'
    assert first['source_name'] == 'TBCA'
    assert first['source_priority'] == 110
    assert any(alias['normalized_alias'] == 'macaxeira cozida' for alias in first['aliases'])



def test_search_fallback_uses_usda_after_brazilian_miss(client, mocker):
    payload = FoodIngestionPayload(
        external_id='usda-apple',
        source_id='usda-apple',
        source_type=SourceType.usda,
        source_name='USDA',
        source_priority=60,
        confidence_score=Decimal('0.7400'),
        name='Apple',
        category_name='Fruits',
        serving_description='100 g',
        serving_size=Decimal('100.00'),
        serving_unit='g',
        calories=Decimal('52.00'),
        carbs=Decimal('14.00'),
        is_generic=True,
        is_branded=False,
    )
    mocker.patch('backend.app.connectors.tbca.TBCAConnector.search', return_value=[])
    mocker.patch('backend.app.connectors.taco.TACOConnector.search', return_value=[])
    mocker.patch('backend.app.services.import_service.USDAConnector', return_value=SimpleNamespace(search=lambda *args, **kwargs: [payload]))

    response = client.get('/foods/search', params={'q': 'apple', 'allow_external_fallback': True})
    assert response.status_code == 200
    assert response.json()['meta']['total'] >= 1
    assert any(item['source_type'] == 'usda' for item in response.json()['data'])



def test_retry_failed_import_job(mocker):
    db = SessionLocal()
    try:
        service = ImportService(db)
        mocker.patch.object(service.off_connector, 'search', side_effect=RuntimeError('temporary upstream error'))
        try:
            service.import_open_food_facts(OpenFoodFactsImportRequest(query='protein bar', page_size=2))
        except RuntimeError:
            pass
        failed_job = service.jobs.list_failed_jobs(limit=1)[0]
        assert failed_job.status == ImportJobStatus.failed
        assert failed_job.request_payload['operation'] == 'import_open_food_facts'

        mocker.patch.object(service.off_connector, 'search', return_value=[])
        retried_job, results = service.retry_job(failed_job.id)
        assert retried_job.request_payload['retry_of_job_id'] == failed_job.id
        assert results == []
    finally:
        db.close()



def test_open_food_facts_batch_import_records_request_payload(mocker):
    db = SessionLocal()
    try:
        service = ImportService(db)
        payload = OpenFoodFactsBatchImportRequest(queries=['protein bar'], barcodes=['3017620422003'], page_size=2)
        mocker.patch.object(service.off_connector, 'fetch_by_barcode', return_value=None)
        mocker.patch.object(service.off_connector, 'search', return_value=[])
        job, results = service.import_open_food_facts_batch(payload)
        assert results == []
        assert job.request_payload['operation'] == 'import_open_food_facts_batch'
        assert job.request_payload['payload']['queries'] == ['protein bar']
        assert job.total_skipped == 2
    finally:
        db.close()



def test_search_fallback_translates_portuguese_query_for_usda(client, mocker):
    captured = {}
    db = SessionLocal()
    try:
        IngestionService(db).upsert_food(
            FoodIngestionPayload(
                external_id='taco-banana-maca-crua',
                source_id='taco-banana-maca-crua',
                source_type=SourceType.taco,
                source_name='TACO',
                source_priority=100,
                confidence_score=Decimal('0.9500'),
                name='Banana, maca, crua',
                category_name='Fruits',
                serving_description='100 g',
                serving_size=Decimal('100.00'),
                serving_unit='g',
                calories=Decimal('87.00'),
                carbs=Decimal('22.00'),
                is_generic=True,
                is_branded=False,
            )
        )
    finally:
        db.close()

    def fake_usda_search(*args, **kwargs):
        captured['query'] = args[0] if args else kwargs.get('query')
        captured['data_type'] = kwargs.get('data_type')
        captured['localized_name'] = kwargs.get('localized_name')
        captured['alias_hints'] = kwargs.get('alias_hints')
        return [
            FoodIngestionPayload(
                external_id='usda-apple-generic',
                source_id='usda-apple-generic',
                source_type=SourceType.usda,
                source_name='USDA',
                source_priority=60,
                confidence_score=Decimal('0.7400'),
                name=kwargs.get('localized_name') or 'Apple',
                category_name='Fruits',
                serving_description='100 g',
                serving_size=Decimal('100.00'),
                serving_unit='g',
                calories=Decimal('52.00'),
                carbs=Decimal('14.00'),
                is_generic=True,
                is_branded=False,
                aliases=list(kwargs.get('alias_hints') or []),
                language='pt-BR',
                country='US',
            )
        ]

    mocker.patch('backend.app.connectors.tbca.TBCAConnector.search', return_value=[])
    mocker.patch('backend.app.connectors.taco.TACOConnector.search', return_value=[])
    mocker.patch('backend.app.services.import_service.USDAConnector', return_value=SimpleNamespace(search=fake_usda_search))

    response = client.get('/foods/search', params={'q': 'maçã', 'allow_external_fallback': True})

    assert response.status_code == 200
    assert captured['query'] == 'apple'
    assert captured['localized_name'] == 'Maca'
    assert 'maçã' in captured['alias_hints']
    assert captured['data_type'] == ['Foundation', 'SR Legacy', 'Survey (FNDDS)']
    assert response.json()['meta']['total'] >= 1
    assert response.json()['data'][0]['name'] == 'Maca'
    assert response.json()['data'][0]['source_type'] == 'usda'



def test_local_usda_is_held_until_tbca_and_taco_return_zero(client, mocker):
    db = SessionLocal()
    try:
        IngestionService(db).upsert_food(
            FoodIngestionPayload(
                external_id='usda-local-maca',
                source_id='usda-local-maca',
                source_type=SourceType.usda,
                source_name='USDA',
                source_priority=60,
                confidence_score=Decimal('0.7400'),
                name='Maca',
                category_name='Fruits',
                serving_description='100 g',
                serving_size=Decimal('100.00'),
                serving_unit='g',
                calories=Decimal('52.00'),
                carbs=Decimal('14.00'),
                is_generic=True,
                is_branded=False,
                aliases=['Ma??'],
                language='pt-BR',
                country='US',
            )
        )
    finally:
        db.close()

    tbca_payload = FoodIngestionPayload(
        external_id='tbca-maca-brasil',
        source_id='tbca-maca-brasil',
        source_type=SourceType.tbca,
        source_name='TBCA',
        source_priority=110,
        confidence_score=Decimal('0.9800'),
        name='Maca, crua, Brasil',
        category_name='Frutas',
        serving_description='100 g',
        serving_size=Decimal('100.00'),
        serving_unit='g',
        calories=Decimal('56.00'),
        carbs=Decimal('15.00'),
        is_generic=True,
        is_branded=False,
        aliases=['Ma??'],
        language='pt-BR',
        country='BR',
    )

    usda_stub = SimpleNamespace(search=lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('USDA should not be called before TBCA/TACO miss')))

    mocker.patch('backend.app.connectors.tbca.TBCAConnector.search', return_value=[tbca_payload])
    mocker.patch('backend.app.connectors.taco.TACOConnector.search', return_value=[])
    mocker.patch('backend.app.services.import_service.USDAConnector', return_value=usda_stub)

    response = client.get('/foods/search', params={'q': 'maca', 'allow_external_fallback': True})

    assert response.status_code == 200
    assert response.json()['meta']['total'] >= 1
    assert response.json()['data'][0]['source_type'] == 'tbca'
    assert response.json()['data'][0]['source_name'] == 'TBCA'
