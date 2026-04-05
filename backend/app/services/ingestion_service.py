from decimal import Decimal
from enum import Enum

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppException
from backend.app.models import Food, FoodAlias, FoodBarcode, FoodSource, SourceType
from backend.app.normalizers.barcode import BarcodeValidationError, validate_barcode
from backend.app.normalizers.nutrition import normalize_unit, to_decimal
from backend.app.normalizers.text import normalize_text
from backend.app.repositories.food_repository import FoodRepository
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.food_classifier import classify_food_kind
from backend.app.services.source_profiles import get_source_profile

CONTENT_FIELDS = [
    'external_id',
    'source_id',
    'source_type',
    'source_name',
    'source_priority',
    'confidence_score',
    'food_kind',
    'name',
    'normalized_name',
    'brand',
    'category',
    'subcategory',
    'description',
    'serving_description',
    'serving_size',
    'serving_unit',
    'calories',
    'protein',
    'carbs',
    'fat',
    'fiber',
    'sugar',
    'sodium',
    'saturated_fat',
    'trans_fat',
    'cholesterol',
    'calcium',
    'iron',
    'potassium',
    'is_generic',
    'is_branded',
    'language',
    'country',
]



def _json_safe(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    return value


class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.food_repository = FoodRepository(db)

    def upsert_food(self, payload: FoodIngestionPayload) -> tuple[Food, str]:
        if not payload.name:
            raise AppException('Food name is required for ingestion.', code='invalid_ingestion_payload')
        profile = get_source_profile(payload.source_type)
        source_name = payload.source_name or profile.source_name
        source_priority = payload.source_priority if payload.source_priority is not None else profile.priority
        confidence_score = to_decimal(payload.confidence_score) or profile.confidence_score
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
        matched_by_source_identity = existing is not None
        if not existing:
            existing = self.food_repository.find_duplicate_candidate(
                normalized_name=normalize_text(payload.name),
                brand_id=brand.id if brand else None,
                serving_size=to_decimal(payload.serving_size),
                category_id=category.id if category else None,
                barcode=primary_barcode,
            )
        action = 'updated' if existing else 'created'
        food = existing or Food(active=True)
        incoming = {
            'external_id': payload.external_id,
            'source_id': payload.source_id or payload.external_id,
            'source_type': payload.source_type,
            'source_name': source_name,
            'source_priority': source_priority,
            'confidence_score': confidence_score,
            'food_kind': payload.food_kind or classify_food_kind(payload.name, is_branded=payload.is_branded, category_name=payload.category_name),
            'name': payload.name.strip(),
            'normalized_name': normalize_text(payload.name),
            'brand': brand,
            'category': category,
            'subcategory': payload.subcategory,
            'description': payload.description,
            'serving_description': payload.serving_description,
            'serving_size': to_decimal(payload.serving_size),
            'serving_unit': normalize_unit(payload.serving_unit),
            'calories': to_decimal(payload.calories),
            'protein': to_decimal(payload.protein),
            'carbs': to_decimal(payload.carbs),
            'fat': to_decimal(payload.fat),
            'fiber': to_decimal(payload.fiber),
            'sugar': to_decimal(payload.sugar),
            'sodium': to_decimal(payload.sodium),
            'saturated_fat': to_decimal(payload.saturated_fat),
            'trans_fat': to_decimal(payload.trans_fat),
            'cholesterol': to_decimal(payload.cholesterol),
            'calcium': to_decimal(payload.calcium),
            'iron': to_decimal(payload.iron),
            'potassium': to_decimal(payload.potassium),
            'is_generic': payload.is_generic,
            'is_branded': payload.is_branded,
            'language': payload.language or profile.default_language,
            'country': payload.country or profile.default_country,
        }
        promote = existing is None or matched_by_source_identity or self._should_promote(food, source_priority, confidence_score)
        if promote:
            self._apply_content(food, incoming, authoritative=True)
        else:
            self._apply_content(food, incoming, authoritative=False)
        self.db.add(food)
        self.db.flush()
        self._ensure_source(food, payload, source_name, source_priority, confidence_score)
        self._ensure_aliases(food, payload.aliases)
        self._ensure_barcodes(food, normalized_barcodes, payload.source_type, payload.external_id)
        self.db.commit()
        self.db.refresh(food)
        return food, action

    def _should_promote(self, food: Food, incoming_priority: int, incoming_confidence: Decimal) -> bool:
        current_priority = food.source_priority or 0
        current_confidence = to_decimal(food.confidence_score) or Decimal('0.0000')
        if incoming_priority > current_priority:
            return True
        if incoming_priority == current_priority and incoming_confidence > current_confidence:
            return True
        return False

    def _apply_content(self, food: Food, incoming: dict, *, authoritative: bool) -> None:
        if authoritative:
            for field in CONTENT_FIELDS:
                setattr(food, field, incoming[field])
            return
        for field in CONTENT_FIELDS:
            value = incoming[field]
            if value in (None, '', False):
                continue
            current = getattr(food, field, None)
            if current in (None, '', False):
                setattr(food, field, value)

    def _ensure_source(self, food: Food, payload: FoodIngestionPayload, source_name: str, source_priority: int, confidence_score: Decimal) -> None:
        existing_source = self.db.scalar(select(FoodSource).where(FoodSource.source_type == payload.source_type, FoodSource.external_id == payload.external_id))
        source_metadata = _json_safe(payload.source_metadata)
        raw_payload = _json_safe(payload.raw_payload)
        if existing_source:
            existing_source.food = food
            existing_source.source_name = source_name
            existing_source.source_priority = source_priority
            existing_source.confidence_score = confidence_score
            existing_source.source_metadata = source_metadata
            existing_source.raw_payload = raw_payload
            self.db.add(existing_source)
            return
        self.db.add(
            FoodSource(
                food=food,
                source_type=payload.source_type,
                source_name=source_name,
                external_id=payload.external_id,
                source_priority=source_priority,
                confidence_score=confidence_score,
                source_metadata=source_metadata,
                raw_payload=raw_payload,
            )
        )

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
