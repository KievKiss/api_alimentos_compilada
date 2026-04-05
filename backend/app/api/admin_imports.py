from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_admin
from backend.app.core.responses import success_response
from backend.app.db.session import get_db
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
from backend.app.schemas.serializers import serialize_food, serialize_foods, serialize_job, serialize_jobs
from backend.app.services.import_service import ImportService

router = APIRouter(prefix='/admin', tags=['Admin Imports'], dependencies=[Depends(get_current_admin)])


@router.post('/import/open-food-facts')
def import_open_food_facts(payload: OpenFoodFactsImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_open_food_facts(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/open-food-facts/batch')
def import_open_food_facts_batch(payload: OpenFoodFactsBatchImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_open_food_facts_batch(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/tbca')
def import_tbca(payload: TBCAImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_tbca(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/tbca/batch')
def import_tbca_batch(payload: TBCABatchImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_tbca_batch(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/taco')
def import_taco(payload: TACOImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_taco(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/taco/batch')
def import_taco_batch(payload: TACOBatchImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_taco_batch(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/usda')
def import_usda(payload: USDAImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_usda(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/usda/batch')
def import_usda_batch(payload: USDABatchImportRequest, db: Session = Depends(get_db)):
    job, foods = ImportService(db).import_usda_batch(payload)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/sync')
def sync(payload: SyncRequest, db: Session = Depends(get_db)):
    return success_response(ImportService(db).sync(payload))


@router.post('/import/jobs/{job_id}/retry')
def retry_job(job_id: int, db: Session = Depends(get_db)):
    job, foods = ImportService(db).retry_job(job_id)
    return success_response(serialize_foods(foods), {'jobId': job.id, 'status': job.status.value})


@router.post('/import/jobs/retry-failed')
def retry_failed_jobs(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    return success_response(ImportService(db).retry_failed_jobs(limit=limit))


@router.get('/import/jobs')
def list_jobs(db: Session = Depends(get_db)):
    return success_response(serialize_jobs(ImportJobRepository(db).list_jobs()))


@router.get('/import/jobs/{job_id}')
def get_job(job_id: int, db: Session = Depends(get_db)):
    return success_response(serialize_job(ImportJobRepository(db).get(job_id)))


@router.post('/fetch/open-food-facts/barcode/{code}')
def fetch_open_food_facts_barcode(code: str, db: Session = Depends(get_db)):
    return success_response(serialize_food(ImportService(db).fetch_open_food_facts_barcode(code)))


@router.post('/fetch/open-food-facts/search')
def fetch_open_food_facts_search(payload: OpenFoodFactsImportRequest, db: Session = Depends(get_db)):
    foods = ImportService(db).search_open_food_facts_and_persist(payload.query or '', page=payload.page, page_size=payload.page_size)
    return success_response(serialize_foods(foods))


@router.post('/fetch/tbca/search')
def fetch_tbca_search(payload: TBCAImportRequest, db: Session = Depends(get_db)):
    _, foods = ImportService(db).import_tbca(payload)
    return success_response(serialize_foods(foods))


@router.post('/fetch/taco/search')
def fetch_taco_search(payload: TACOImportRequest, db: Session = Depends(get_db)):
    _, foods = ImportService(db).import_taco(payload)
    return success_response(serialize_foods(foods))


@router.post('/fetch/usda/search')
def fetch_usda_search(payload: USDAImportRequest, db: Session = Depends(get_db)):
    _, foods = ImportService(db).import_usda(payload)
    return success_response(serialize_foods(foods))
