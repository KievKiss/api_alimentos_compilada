from decimal import Decimal

from backend.app.db.session import SessionLocal
from backend.app.models import ImportJobStatus, SourceType
from backend.app.schemas.imports import OpenFoodFactsBatchImportRequest, OpenFoodFactsImportRequest
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.import_service import ImportService


def test_search_fallback_uses_external_import(client, mocker):
    payload = FoodIngestionPayload(
        external_id='usda-apple',
        source_id='usda-apple',
        source_type=SourceType.usda,
        name='Apple',
        category_name='Fruits',
        calories=Decimal('52.00'),
        carbs=Decimal('14.00'),
        is_generic=True,
        is_branded=False,
    )
    mocker.patch('backend.app.connectors.usda.USDAConnector.search', return_value=[payload])

    response = client.get('/foods/search', params={'q': 'apple', 'allow_external_fallback': True})
    assert response.status_code == 200
    assert response.json()['meta']['total'] >= 1
    assert any(item['name'] == 'Apple' for item in response.json()['data'])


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
