from typing import Any

from pydantic import BaseModel, ConfigDict


class Envelope(BaseModel):
    success: bool
    data: Any = None
    meta: dict[str, Any] | None = None
    error: dict[str, Any] | None = None


class PaginationMeta(BaseModel):
    page: int
    limit: int
    total: int
    totalPages: int


class MessageResponse(BaseModel):
    message: str


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
