from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from backend.app.models import ImportJobStatus, SourceType
from backend.app.schemas.common import ORMModel


class OpenFoodFactsImportRequest(BaseModel):
    query: str | None = Field(default=None, max_length=255)
    page: int = 1
    page_size: int = Field(default=20, ge=1, le=100)
    barcode: str | None = None
    store_payload: bool = True


class USDAImportRequest(BaseModel):
    query: str = Field(min_length=2, max_length=255)
    page_number: int = 1
    page_size: int = Field(default=20, ge=1, le=100)
    data_type: list[str] | None = None
    localized_name: str | None = Field(default=None, max_length=255)
    alias_hints: list[str] = Field(default_factory=list)
    store_payload: bool = True


class TBCAImportRequest(BaseModel):
    query: str = Field(min_length=2, max_length=255)
    page_size: int = Field(default=10, ge=1, le=25)
    store_payload: bool = True


class TACOImportRequest(BaseModel):
    query: str = Field(min_length=2, max_length=255)
    page_size: int = Field(default=10, ge=1, le=25)
    store_payload: bool = True


class OpenFoodFactsBatchImportRequest(BaseModel):
    queries: list[str] = Field(default_factory=list)
    barcodes: list[str] = Field(default_factory=list)
    page_size: int = Field(default=20, ge=1, le=100)
    store_payload: bool = True

    @model_validator(mode='after')
    def validate_entries(self):
        if not self.queries and not self.barcodes:
            raise ValueError('Provide at least one query or barcode.')
        return self


class USDABatchImportRequest(BaseModel):
    queries: list[str] = Field(default_factory=list)
    page_size: int = Field(default=20, ge=1, le=100)
    data_type: list[str] | None = None
    store_payload: bool = True

    @model_validator(mode='after')
    def validate_entries(self):
        if not self.queries:
            raise ValueError('Provide at least one USDA query.')
        return self


class TBCABatchImportRequest(BaseModel):
    queries: list[str] = Field(default_factory=list)
    page_size: int = Field(default=10, ge=1, le=25)
    store_payload: bool = True

    @model_validator(mode='after')
    def validate_entries(self):
        if not self.queries:
            raise ValueError('Provide at least one TBCA query.')
        return self


class TACOBatchImportRequest(BaseModel):
    queries: list[str] = Field(default_factory=list)
    page_size: int = Field(default=10, ge=1, le=25)
    store_payload: bool = True

    @model_validator(mode='after')
    def validate_entries(self):
        if not self.queries:
            raise ValueError('Provide at least one TACO query.')
        return self


class SyncRequest(BaseModel):
    brazilian_query: str | None = Field(default='arroz branco cozido', max_length=255)
    open_food_facts_query: str | None = Field(default='protein bar', max_length=255)
    usda_query: str | None = Field(default='apple', max_length=255)
    tbca_page_size: int = Field(default=10, ge=1, le=25)
    taco_page_size: int = Field(default=10, ge=1, le=25)
    off_page_size: int = Field(default=20, ge=1, le=100)
    usda_page_size: int = Field(default=20, ge=1, le=100)


class ImportJobRead(ORMModel):
    id: int
    source_type: SourceType
    status: ImportJobStatus
    total_processed: int
    total_created: int
    total_updated: int
    total_skipped: int
    total_failed: int
    started_at: datetime
    finished_at: datetime | None = None
    request_payload: dict | None = None
    logs: str | None = None
