from backend.app.connectors.open_food_facts import OpenFoodFactsConnector
from backend.app.connectors.taco import TACOConnector
from backend.app.connectors.tbca import TBCAConnector
from backend.app.connectors.usda import USDAConnector
from backend.app.core.exceptions import AppException
from backend.app.models import ImportJob, ImportJobStatus, SourceType
from backend.app.repositories.import_job_repository import ImportJobRepository
from backend.app.schemas.imports import (
    OpenFoodFactsBatchImportRequest,
    OpenFoodFactsImportRequest,
    SyncRequest,
    TACOBatchImportRequest,
    TACOImportRequest,
    TBCABatchImportRequest,
    TBCAImportRequest,
    USDABatchImportRequest,
    USDAImportRequest,
)
from backend.app.services.ingestion_service import IngestionService


class ImportService:
    def __init__(self, db):
        self.db = db
        self.ingestion_service = IngestionService(db)
        self.jobs = ImportJobRepository(db)
        self.off_connector = OpenFoodFactsConnector()
        self.tbca_connector = TBCAConnector()
        self.taco_connector = TACOConnector()

    def _start_job(self, source_type: SourceType, operation: str, payload: dict, retry_of_job_id: int | None = None) -> ImportJob:
        request_payload = {'operation': operation, 'payload': payload}
        if retry_of_job_id is not None:
            request_payload['retry_of_job_id'] = retry_of_job_id
        return self.jobs.create(source_type, request_payload=request_payload)

    def _complete_job(self, job: ImportJob, log_lines: list[str]) -> ImportJob:
        status = ImportJobStatus.completed
        if job.total_failed and job.total_processed == 0:
            status = ImportJobStatus.failed
        return self.jobs.finish(job, status=status, logs='\n'.join(log_lines))

    def _fail_job(self, job: ImportJob, exc: Exception, log_lines: list[str]) -> ImportJob:
        self.db.rollback()
        fresh_job = self.jobs.get(job.id)
        if not fresh_job:
            raise exc
        fresh_job.total_failed += 1
        log_lines.append(f'Fatal error: {exc}')
        return self.jobs.finish(fresh_job, status=ImportJobStatus.failed, logs='\n'.join(log_lines))

    def _persist_items(self, job: ImportJob, items: list, log_lines: list[str], context: str) -> list:
        results = []
        for item in items:
            food, action = self.ingestion_service.upsert_food(item)
            results.append(food)
            job.total_processed += 1
            if action == 'created':
                job.total_created += 1
            else:
                job.total_updated += 1
        log_lines.append(f'{context}: processed={len(results)} created={job.total_created} updated={job.total_updated}')
        return results

    def import_open_food_facts(self, payload: OpenFoodFactsImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.open_food_facts, 'import_open_food_facts', payload.model_dump(), retry_of_job_id)
        log_lines = ['Open Food Facts import started.']
        try:
            if payload.barcode:
                item = self.off_connector.fetch_by_barcode(payload.barcode, store_payload=payload.store_payload)
                items = [item] if item else []
                if not items:
                    job.total_skipped += 1
                    log_lines.append(f'barcode={payload.barcode}: no result found')
            elif payload.query:
                items = self.off_connector.search(
                    payload.query,
                    page=payload.page,
                    page_size=payload.page_size,
                    store_payload=payload.store_payload,
                )
                if not items:
                    job.total_skipped += 1
                    log_lines.append(f'query={payload.query}: no result found')
            else:
                raise AppException('Provide either barcode or query for Open Food Facts import.', code='invalid_import_request')
            results = self._persist_items(job, items, log_lines, 'open_food_facts') if items else []
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def import_open_food_facts_batch(
        self,
        payload: OpenFoodFactsBatchImportRequest,
        retry_of_job_id: int | None = None,
    ):
        job = self._start_job(SourceType.open_food_facts, 'import_open_food_facts_batch', payload.model_dump(), retry_of_job_id)
        log_lines = ['Open Food Facts batch import started.']
        results = []
        try:
            for barcode in payload.barcodes:
                try:
                    item = self.off_connector.fetch_by_barcode(barcode, store_payload=payload.store_payload)
                    if item:
                        results.extend(self._persist_items(job, [item], log_lines, f'barcode={barcode}'))
                    else:
                        job.total_skipped += 1
                        log_lines.append(f'barcode={barcode}: no result found')
                except Exception as exc:
                    job.total_failed += 1
                    log_lines.append(f'barcode={barcode}: failed - {exc}')
            for query in payload.queries:
                try:
                    items = self.off_connector.search(query, page=1, page_size=payload.page_size, store_payload=payload.store_payload)
                    if items:
                        results.extend(self._persist_items(job, items, log_lines, f'query={query}'))
                    else:
                        job.total_skipped += 1
                        log_lines.append(f'query={query}: no result found')
                except Exception as exc:
                    job.total_failed += 1
                    log_lines.append(f'query={query}: failed - {exc}')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def fetch_open_food_facts_barcode(self, barcode: str):
        payload = OpenFoodFactsImportRequest(barcode=barcode, store_payload=True)
        _, results = self.import_open_food_facts(payload)
        return results[0] if results else None

    def search_open_food_facts_and_persist(self, query: str, page: int = 1, page_size: int = 20):
        payload = OpenFoodFactsImportRequest(query=query, page=page, page_size=page_size, store_payload=True)
        _, results = self.import_open_food_facts(payload)
        return results

    def import_tbca(self, payload: TBCAImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.tbca, 'import_tbca', payload.model_dump(), retry_of_job_id)
        log_lines = ['TBCA import started.']
        try:
            items = self.tbca_connector.search(payload.query, page_size=payload.page_size, store_payload=payload.store_payload)
            if not items:
                job.total_skipped += 1
                log_lines.append(f'query={payload.query}: no result found')
                results = []
            else:
                results = self._persist_items(job, items, log_lines, 'tbca')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def import_tbca_batch(self, payload: TBCABatchImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.tbca, 'import_tbca_batch', payload.model_dump(), retry_of_job_id)
        log_lines = ['TBCA batch import started.']
        results = []
        try:
            for query in payload.queries:
                try:
                    items = self.tbca_connector.search(query, page_size=payload.page_size, store_payload=payload.store_payload)
                    if items:
                        results.extend(self._persist_items(job, items, log_lines, f'query={query}'))
                    else:
                        job.total_skipped += 1
                        log_lines.append(f'query={query}: no result found')
                except Exception as exc:
                    job.total_failed += 1
                    log_lines.append(f'query={query}: failed - {exc}')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def import_taco(self, payload: TACOImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.taco, 'import_taco', payload.model_dump(), retry_of_job_id)
        log_lines = ['TACO import started.']
        try:
            items = self.taco_connector.search(payload.query, page_size=payload.page_size, store_payload=payload.store_payload)
            if not items:
                job.total_skipped += 1
                log_lines.append(f'query={payload.query}: no result found')
                results = []
            else:
                results = self._persist_items(job, items, log_lines, 'taco')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def import_taco_batch(self, payload: TACOBatchImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.taco, 'import_taco_batch', payload.model_dump(), retry_of_job_id)
        log_lines = ['TACO batch import started.']
        results = []
        try:
            for query in payload.queries:
                try:
                    items = self.taco_connector.search(query, page_size=payload.page_size, store_payload=payload.store_payload)
                    if items:
                        results.extend(self._persist_items(job, items, log_lines, f'query={query}'))
                    else:
                        job.total_skipped += 1
                        log_lines.append(f'query={query}: no result found')
                except Exception as exc:
                    job.total_failed += 1
                    log_lines.append(f'query={query}: failed - {exc}')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def import_usda(self, payload: USDAImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.usda, 'import_usda', payload.model_dump(), retry_of_job_id)
        log_lines = ['USDA import started.']
        try:
            connector = USDAConnector()
            items = connector.search(
                payload.query,
                page_number=payload.page_number,
                page_size=payload.page_size,
                data_type=payload.data_type,
                store_payload=payload.store_payload,
                alias_hints=payload.alias_hints,
                localized_name=payload.localized_name,
            )
            if not items:
                job.total_skipped += 1
                log_lines.append(f'query={payload.query}: no result found')
                results = []
            else:
                results = self._persist_items(job, items, log_lines, 'usda')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def import_usda_batch(self, payload: USDABatchImportRequest, retry_of_job_id: int | None = None):
        job = self._start_job(SourceType.usda, 'import_usda_batch', payload.model_dump(), retry_of_job_id)
        log_lines = ['USDA batch import started.']
        results = []
        try:
            connector = USDAConnector()
            for query in payload.queries:
                try:
                    items = connector.search(
                        query,
                        page_number=1,
                        page_size=payload.page_size,
                        data_type=payload.data_type,
                        store_payload=payload.store_payload,
                    )
                    if items:
                        results.extend(self._persist_items(job, items, log_lines, f'query={query}'))
                    else:
                        job.total_skipped += 1
                        log_lines.append(f'query={query}: no result found')
                except Exception as exc:
                    job.total_failed += 1
                    log_lines.append(f'query={query}: failed - {exc}')
            self._complete_job(job, log_lines)
            return job, results
        except Exception as exc:
            self._fail_job(job, exc, log_lines)
            raise

    def retry_job(self, job_id: int):
        job = self.jobs.get(job_id)
        if not job:
            raise AppException('Import job not found.', code='import_job_not_found', status_code=404)
        if not job.request_payload:
            raise AppException('This import job cannot be retried because request payload is missing.', code='import_job_not_retryable', status_code=400)
        operation = job.request_payload.get('operation')
        payload = job.request_payload.get('payload', {})
        if operation == 'import_open_food_facts':
            return self.import_open_food_facts(OpenFoodFactsImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_open_food_facts_batch':
            return self.import_open_food_facts_batch(OpenFoodFactsBatchImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_tbca':
            return self.import_tbca(TBCAImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_tbca_batch':
            return self.import_tbca_batch(TBCABatchImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_taco':
            return self.import_taco(TACOImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_taco_batch':
            return self.import_taco_batch(TACOBatchImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_usda':
            return self.import_usda(USDAImportRequest(**payload), retry_of_job_id=job_id)
        if operation == 'import_usda_batch':
            return self.import_usda_batch(USDABatchImportRequest(**payload), retry_of_job_id=job_id)
        raise AppException('Unsupported import job type for retry.', code='import_job_not_retryable', status_code=400)

    def retry_failed_jobs(self, limit: int = 20):
        retried = []
        for job in self.jobs.list_failed_jobs(limit=limit):
            try:
                retried_job, results = self.retry_job(job.id)
                retried.append({'originalJobId': job.id, 'retryJobId': retried_job.id, 'results': len(results)})
            except Exception as exc:
                retried.append({'originalJobId': job.id, 'error': str(exc)})
        return retried

    def sync(self, payload: SyncRequest):
        synced = {'tbca': 0, 'taco': 0, 'open_food_facts': 0, 'usda': 0}
        if payload.brazilian_query:
            _, tbca_results = self.import_tbca(TBCAImportRequest(query=payload.brazilian_query, page_size=payload.tbca_page_size))
            synced['tbca'] = len(tbca_results)
            _, taco_results = self.import_taco(TACOImportRequest(query=payload.brazilian_query, page_size=payload.taco_page_size))
            synced['taco'] = len(taco_results)
        if payload.open_food_facts_query:
            _, off_results = self.import_open_food_facts(
                OpenFoodFactsImportRequest(query=payload.open_food_facts_query, page=1, page_size=payload.off_page_size)
            )
            synced['open_food_facts'] = len(off_results)
        if payload.usda_query:
            _, usda_results = self.import_usda(
                USDAImportRequest(query=payload.usda_query, page_number=1, page_size=payload.usda_page_size)
            )
            synced['usda'] = len(usda_results)
        return synced
