from datetime import datetime

from pydantic import BaseModel, Field

from backend.app.models import FoodKind, SourceType
from backend.app.schemas.common import ORMModel


class BrandRead(ORMModel):
    id: int
    name: str
    normalized_name: str


class CategoryRead(ORMModel):
    id: int
    name: str
    normalized_name: str
    parent_id: int | None = None


class FoodBarcodeRead(ORMModel):
    id: int
    barcode: str
    barcode_type: str
    source_type: SourceType
    source_id: str | None = None
    is_primary: bool


class FoodAliasRead(ORMModel):
    id: int
    alias: str
    normalized_alias: str


class FoodSourceRead(ORMModel):
    id: int
    source_type: SourceType
    source_name: str
    external_id: str
    source_priority: int
    confidence_score: float | None = None
    source_metadata: dict | None = None
    imported_at: datetime
    updated_at: datetime


class FoodRead(ORMModel):
    id: int
    external_id: str | None = None
    source_id: str | None = None
    source_type: SourceType
    source_name: str
    source_priority: int
    confidence_score: float | None = None
    food_kind: FoodKind
    name: str
    normalized_name: str
    subcategory: str | None = None
    description: str | None = None
    serving_description: str | None = None
    serving_size: float | None = None
    serving_unit: str | None = None
    calories: float | None = None
    protein: float | None = None
    carbs: float | None = None
    fat: float | None = None
    fiber: float | None = None
    sugar: float | None = None
    sodium: float | None = None
    saturated_fat: float | None = None
    trans_fat: float | None = None
    cholesterol: float | None = None
    calcium: float | None = None
    iron: float | None = None
    potassium: float | None = None
    is_generic: bool
    is_branded: bool
    language: str
    country: str | None = None
    active: bool
    brand: BrandRead | None = None
    category: CategoryRead | None = None
    barcodes: list[FoodBarcodeRead] = []
    aliases: list[FoodAliasRead] = []
    sources: list[FoodSourceRead] = []


class FoodCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    brand_name: str | None = Field(default=None, max_length=255)
    category_name: str | None = Field(default=None, max_length=255)
    subcategory: str | None = Field(default=None, max_length=255)
    description: str | None = None
    serving_description: str | None = Field(default=None, max_length=255)
    serving_size: float | None = None
    serving_unit: str | None = Field(default=None, max_length=50)
    calories: float | None = None
    protein: float | None = None
    carbs: float | None = None
    fat: float | None = None
    fiber: float | None = None
    sugar: float | None = None
    sodium: float | None = None
    saturated_fat: float | None = None
    trans_fat: float | None = None
    cholesterol: float | None = None
    calcium: float | None = None
    iron: float | None = None
    potassium: float | None = None
    is_generic: bool = True
    is_branded: bool = False
    food_kind: FoodKind | None = None
    language: str = 'pt-BR'
    country: str | None = None
    aliases: list[str] = []
    barcodes: list[str] = []


class FoodUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    brand_name: str | None = Field(default=None, max_length=255)
    category_name: str | None = Field(default=None, max_length=255)
    subcategory: str | None = Field(default=None, max_length=255)
    description: str | None = None
    serving_description: str | None = Field(default=None, max_length=255)
    serving_size: float | None = None
    serving_unit: str | None = Field(default=None, max_length=50)
    calories: float | None = None
    protein: float | None = None
    carbs: float | None = None
    fat: float | None = None
    fiber: float | None = None
    sugar: float | None = None
    sodium: float | None = None
    saturated_fat: float | None = None
    trans_fat: float | None = None
    cholesterol: float | None = None
    calcium: float | None = None
    iron: float | None = None
    potassium: float | None = None
    is_generic: bool | None = None
    is_branded: bool | None = None
    food_kind: FoodKind | None = None
    language: str | None = None
    country: str | None = None
    active: bool | None = None


class BarcodeCreate(BaseModel):
    barcode: str = Field(min_length=8, max_length=32)
    is_primary: bool = True


class AliasCreate(BaseModel):
    alias: str = Field(min_length=2, max_length=255)


class FoodFilters(BaseModel):
    page: int = 1
    limit: int = 20
    min_calories: float | None = None
    max_calories: float | None = None
    min_protein: float | None = None
    max_protein: float | None = None
    min_carbs: float | None = None
    max_carbs: float | None = None
    min_fat: float | None = None
    max_fat: float | None = None
    category: str | None = None
    brand: str | None = None
    is_generic: bool | None = None
    is_branded: bool | None = None
    food_kind: FoodKind | None = None
