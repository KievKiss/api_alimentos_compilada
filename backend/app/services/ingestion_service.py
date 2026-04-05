from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppException
from backend.app.models import Food, FoodAlias, FoodBarcode, FoodSource, SourceType
from backend.app.normalizers.barcode import BarcodeValidationError, validate_barcode
from backend.app.normalizers.nutrition import normalize_unit, to_decimal
from backend.app.normalizers.text import normalize_text
from backend.app.repositories.food_repository import FoodRepository
from backend.app.schemas.ingestion import FoodIngestionPayload


class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.food_repository = FoodRepository(db)

    def upsert_food(self, payload: FoodIngestionPayload) -> tuple[Food, str]:
        if not payload.name:
            raise AppException('Food name is required for ingestion.', code='invalid_ingestion_payload')
        brand = self.food_repository.get_or_create_brand(payload.brand_name)
        category = self.food_repository.get_or_create_category(payload.category_name)
        primary_barcode = None
        normalized_barcodes: list[tuple[str, object, bool]] = []
        for barcode_item in payload.barcodes:
            try:
                normalized, barcode_type = validate_barcode(barcode_item.barcode)
                normalized_barcodes.append((normalized, barcode_type, barcode_item.is_primary))
                if barcode_item.is_primary:
                    primary_barcode = normalized
            except BarcodeValidationError:
                continue
        existing = self.food_repository.get_by_source_identity(payload.source_type, payload.external_id)
        if not existing:
            existing = self.food_repository.find_duplicate_candidate(
                normalized_name=normalize_text(payload.name),
                brand_id=brand.id if brand else None,
                serving_size=to_decimal(payload.serving_size),
                category_id=category.id if category else None,
                barcode=primary_barcode,
            )
        action = 'updated' if existing else 'created'
        food = existing or Food(source_type=payload.source_type, active=True)
        food.external_id = payload.external_id
        food.source_id = payload.source_id or payload.external_id
        food.name = payload.name.strip()
        food.normalized_name = normalize_text(payload.name)
        food.brand = brand
        food.category = category
        food.subcategory = payload.subcategory
        food.description = payload.description
        food.serving_size = to_decimal(payload.serving_size)
        food.serving_unit = normalize_unit(payload.serving_unit)
        food.calories = to_decimal(payload.calories)
        food.protein = to_decimal(payload.protein)
        food.carbs = to_decimal(payload.carbs)
        food.fat = to_decimal(payload.fat)
        food.fiber = to_decimal(payload.fiber)
        food.sugar = to_decimal(payload.sugar)
        food.sodium = to_decimal(payload.sodium)
        food.saturated_fat = to_decimal(payload.saturated_fat)
        food.trans_fat = to_decimal(payload.trans_fat)
        food.cholesterol = to_decimal(payload.cholesterol)
        food.calcium = to_decimal(payload.calcium)
        food.iron = to_decimal(payload.iron)
        food.potassium = to_decimal(payload.potassium)
        food.is_generic = payload.is_generic
        food.is_branded = payload.is_branded
        food.language = payload.language
        food.country = payload.country
        self.db.add(food)
        self.db.flush()
        self._ensure_source(food, payload)
        self._ensure_aliases(food, payload.aliases)
        self._ensure_barcodes(food, normalized_barcodes, payload.source_type, payload.external_id)
        self.db.commit()
        self.db.refresh(food)
        return food, action

    def _ensure_source(self, food: Food, payload: FoodIngestionPayload) -> None:
        existing_source = self.db.scalar(select(FoodSource).where(FoodSource.source_type == payload.source_type, FoodSource.external_id == payload.external_id))
        if existing_source:
            existing_source.food = food
            existing_source.raw_payload = payload.raw_payload
            self.db.add(existing_source)
            return
        self.db.add(FoodSource(food=food, source_type=payload.source_type, external_id=payload.external_id, raw_payload=payload.raw_payload))

    def _ensure_aliases(self, food: Food, aliases: list[str]) -> None:
        existing = {alias.normalized_alias for alias in food.aliases}
        for alias in aliases:
            normalized = normalize_text(alias)
            if not normalized or normalized == food.normalized_name or normalized in existing:
                continue
            self.db.add(FoodAlias(food=food, alias=alias.strip(), normalized_alias=normalized))
            existing.add(normalized)

    def _ensure_barcodes(self, food: Food, barcodes: list[tuple[str, object, bool]], source_type: SourceType, source_id: str) -> None:
        existing = {item.barcode for item in food.barcodes}
        for barcode, barcode_type, is_primary in barcodes:
            if barcode in existing:
                continue
            record = self.db.scalar(select(FoodBarcode).where(FoodBarcode.barcode == barcode))
            if record and record.food_id != food.id:
                record.food = food
                record.barcode_type = barcode_type
                record.source_type = source_type
                record.source_id = source_id
                record.is_primary = is_primary
                self.db.add(record)
                continue
            self.db.add(FoodBarcode(food=food, barcode=barcode, barcode_type=barcode_type, source_type=source_type, source_id=source_id, is_primary=is_primary))
            existing.add(barcode)
