from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.core.responses import success_response
from backend.app.db.session import get_db
from backend.app.models import FoodKind, SourceType
from backend.app.schemas.foods import FoodFilters
from backend.app.schemas.serializers import serialize_food, serialize_foods
from backend.app.services.food_service import FoodService

router = APIRouter(prefix='/foods', tags=['Foods'])


@router.get('')
def list_foods(page: int = Query(default=1, ge=1), limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    foods, meta = FoodService(db).list_foods(page, limit)
    return success_response(serialize_foods(foods), meta)


@router.get('/search')
def search_foods(
    q: str = Query(min_length=1),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    allow_external_fallback: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    foods, meta = FoodService(db).search(q, page, limit, allow_fallback=allow_external_fallback)
    return success_response(serialize_foods(foods), meta)


@router.get('/autocomplete')
def autocomplete(q: str = Query(min_length=1), limit: int = Query(default=10, ge=1, le=20), db: Session = Depends(get_db)):
    foods = FoodService(db).autocomplete(q, limit)
    return success_response(serialize_foods(foods), {'limit': limit})


@router.get('/barcode/{code}')
def get_by_barcode(code: str, allow_external_fallback: bool = Query(default=False), db: Session = Depends(get_db)):
    food = FoodService(db).get_by_barcode(code, allow_fallback=allow_external_fallback)
    return success_response(serialize_food(food))


@router.get('/filter')
def filter_foods(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    min_calories: float | None = None,
    max_calories: float | None = None,
    min_protein: float | None = None,
    max_protein: float | None = None,
    min_carbs: float | None = None,
    max_carbs: float | None = None,
    min_fat: float | None = None,
    max_fat: float | None = None,
    category: str | None = None,
    brand: str | None = None,
    is_generic: bool | None = None,
    is_branded: bool | None = None,
    food_kind: FoodKind | None = None,
    db: Session = Depends(get_db),
):
    filters = FoodFilters(
        page=page,
        limit=limit,
        min_calories=min_calories,
        max_calories=max_calories,
        min_protein=min_protein,
        max_protein=max_protein,
        min_carbs=min_carbs,
        max_carbs=max_carbs,
        min_fat=min_fat,
        max_fat=max_fat,
        category=category,
        brand=brand,
        is_generic=is_generic,
        is_branded=is_branded,
        food_kind=food_kind,
    )
    foods, meta = FoodService(db).filters(filters)
    return success_response(serialize_foods(foods), meta)


@router.get('/source/{source_type}/{external_id}')
def get_by_source(source_type: SourceType, external_id: str, db: Session = Depends(get_db)):
    food = FoodService(db).get_by_source(source_type, external_id)
    return success_response(serialize_food(food))


@router.get('/{food_id}')
def get_food(food_id: int, db: Session = Depends(get_db)):
    food = FoodService(db).get_or_404(food_id)
    return success_response(serialize_food(food))
