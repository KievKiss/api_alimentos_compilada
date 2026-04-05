from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_admin
from backend.app.core.responses import success_response
from backend.app.db.session import get_db
from backend.app.schemas.foods import AliasCreate, BarcodeCreate, FoodCreate, FoodUpdate
from backend.app.schemas.serializers import serialize_food
from backend.app.services.food_service import FoodService

router = APIRouter(prefix='/admin/foods', tags=['Admin Foods'], dependencies=[Depends(get_current_admin)])


@router.post('')
def create_food(payload: FoodCreate, db: Session = Depends(get_db)):
    return success_response(serialize_food(FoodService(db).create_manual_food(payload)))


@router.put('/{food_id}')
def update_food(food_id: int, payload: FoodUpdate, db: Session = Depends(get_db)):
    return success_response(serialize_food(FoodService(db).update_food(food_id, payload)))


@router.delete('/{food_id}')
def delete_food(food_id: int, db: Session = Depends(get_db)):
    return success_response(serialize_food(FoodService(db).soft_delete_food(food_id)))


@router.post('/{food_id}/barcodes')
def add_barcode(food_id: int, payload: BarcodeCreate, db: Session = Depends(get_db)):
    return success_response(serialize_food(FoodService(db).add_barcode(food_id, payload.barcode, payload.is_primary)))


@router.delete('/{food_id}/barcodes/{barcode_id}')
def delete_barcode(food_id: int, barcode_id: int, db: Session = Depends(get_db)):
    return success_response(serialize_food(FoodService(db).delete_barcode(food_id, barcode_id)))


@router.post('/{food_id}/aliases')
def add_alias(food_id: int, payload: AliasCreate, db: Session = Depends(get_db)):
    return success_response(serialize_food(FoodService(db).add_alias(food_id, payload.alias)))
