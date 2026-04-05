from decimal import Decimal

from pydantic import BaseModel, Field

from backend.app.models import FoodKind, SourceType


class IngestionBarcode(BaseModel):
    barcode: str
    is_primary: bool = True


class IngestionSource(BaseModel):
    source_type: SourceType
    external_id: str
    raw_payload: dict | None = None


class FoodIngestionPayload(BaseModel):
    external_id: str
    source_id: str | None = None
    source_type: SourceType
    source_name: str | None = None
    source_priority: int | None = None
    confidence_score: Decimal | None = None
    food_kind: FoodKind = FoodKind.generic
    name: str
    brand_name: str | None = None
    category_name: str | None = None
    subcategory: str | None = None
    description: str | None = None
    serving_description: str | None = None
    serving_size: Decimal | None = None
    serving_unit: str | None = None
    calories: Decimal | None = None
    protein: Decimal | None = None
    carbs: Decimal | None = None
    fat: Decimal | None = None
    fiber: Decimal | None = None
    sugar: Decimal | None = None
    sodium: Decimal | None = None
    saturated_fat: Decimal | None = None
    trans_fat: Decimal | None = None
    cholesterol: Decimal | None = None
    calcium: Decimal | None = None
    iron: Decimal | None = None
    potassium: Decimal | None = None
    is_generic: bool = False
    is_branded: bool = False
    language: str = 'pt-BR'
    country: str | None = None
    aliases: list[str] = Field(default_factory=list)
    barcodes: list[IngestionBarcode] = Field(default_factory=list)
    source_metadata: dict | None = None
    raw_payload: dict | None = None
