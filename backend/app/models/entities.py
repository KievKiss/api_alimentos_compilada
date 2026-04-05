import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.session import Base


class SourceType(str, enum.Enum):
    manual = 'manual'
    tbca = 'tbca'
    taco = 'taco'
    open_food_facts = 'open_food_facts'
    usda = 'usda'


class FoodKind(str, enum.Enum):
    generic = 'generic'
    culinary_preparation = 'culinary_preparation'
    industrialized = 'industrialized'
    manual = 'manual'


class ImportJobStatus(str, enum.Enum):
    pending = 'pending'
    running = 'running'
    completed = 'completed'
    failed = 'failed'


class BarcodeType(str, enum.Enum):
    ean8 = 'EAN8'
    upc = 'UPC'
    ean13 = 'EAN13'
    gtin14 = 'GTIN14'
    unknown = 'UNKNOWN'


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class AdminUser(TimestampMixin, Base):
    __tablename__ = 'admin_users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Brand(Base):
    __tablename__ = 'brands'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    foods: Mapped[list['Food']] = relationship(back_populates='brand')


class Category(Base):
    __tablename__ = 'categories'
    __table_args__ = (UniqueConstraint('normalized_name', 'parent_id', name='uq_categories_normalized_parent'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey('categories.id', ondelete='SET NULL'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    parent: Mapped['Category | None'] = relationship(remote_side=[id], backref='children')
    foods: Mapped[list['Food']] = relationship(back_populates='category')


class Food(TimestampMixin, Base):
    __tablename__ = 'foods'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    external_id: Mapped[str | None] = mapped_column(String(100), index=True)
    source_id: Mapped[str | None] = mapped_column(String(100))
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, native_enum=False), nullable=False, index=True)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False, default='MANUAL')
    source_priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    confidence_score: Mapped[float | None] = mapped_column(Numeric(5, 4))
    food_kind: Mapped[FoodKind] = mapped_column(
        Enum(FoodKind, native_enum=False), nullable=False, default=FoodKind.generic, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    brand_id: Mapped[int | None] = mapped_column(ForeignKey('brands.id', ondelete='SET NULL'))
    category_id: Mapped[int | None] = mapped_column(ForeignKey('categories.id', ondelete='SET NULL'))
    subcategory: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    serving_description: Mapped[str | None] = mapped_column(String(255))
    serving_size: Mapped[float | None] = mapped_column(Numeric(10, 2))
    serving_unit: Mapped[str | None] = mapped_column(String(50))
    calories: Mapped[float | None] = mapped_column(Numeric(10, 2))
    protein: Mapped[float | None] = mapped_column(Numeric(10, 2))
    carbs: Mapped[float | None] = mapped_column(Numeric(10, 2))
    fat: Mapped[float | None] = mapped_column(Numeric(10, 2))
    fiber: Mapped[float | None] = mapped_column(Numeric(10, 2))
    sugar: Mapped[float | None] = mapped_column(Numeric(10, 2))
    sodium: Mapped[float | None] = mapped_column(Numeric(10, 2))
    saturated_fat: Mapped[float | None] = mapped_column(Numeric(10, 2))
    trans_fat: Mapped[float | None] = mapped_column(Numeric(10, 2))
    cholesterol: Mapped[float | None] = mapped_column(Numeric(10, 2))
    calcium: Mapped[float | None] = mapped_column(Numeric(10, 2))
    iron: Mapped[float | None] = mapped_column(Numeric(10, 2))
    potassium: Mapped[float | None] = mapped_column(Numeric(10, 2))
    is_generic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_branded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    language: Mapped[str] = mapped_column(String(20), default='pt-BR', nullable=False)
    country: Mapped[str | None] = mapped_column(String(10))
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    brand: Mapped['Brand | None'] = relationship(back_populates='foods')
    category: Mapped['Category | None'] = relationship(back_populates='foods')
    barcodes: Mapped[list['FoodBarcode']] = relationship(back_populates='food', cascade='all, delete-orphan')
    aliases: Mapped[list['FoodAlias']] = relationship(back_populates='food', cascade='all, delete-orphan')
    sources: Mapped[list['FoodSource']] = relationship(back_populates='food', cascade='all, delete-orphan')


class FoodBarcode(Base):
    __tablename__ = 'food_barcodes'
    __table_args__ = (UniqueConstraint('barcode', name='uq_food_barcodes_barcode'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    food_id: Mapped[int] = mapped_column(ForeignKey('foods.id', ondelete='CASCADE'), nullable=False)
    barcode: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    barcode_type: Mapped[BarcodeType] = mapped_column(Enum(BarcodeType, native_enum=False), nullable=False)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, native_enum=False), nullable=False)
    source_id: Mapped[str | None] = mapped_column(String(100))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    food: Mapped['Food'] = relationship(back_populates='barcodes')


class FoodAlias(Base):
    __tablename__ = 'food_aliases'
    __table_args__ = (UniqueConstraint('food_id', 'normalized_alias', name='uq_food_aliases_food_alias'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    food_id: Mapped[int] = mapped_column(ForeignKey('foods.id', ondelete='CASCADE'), nullable=False)
    alias: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_alias: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    food: Mapped['Food'] = relationship(back_populates='aliases')


class FoodSource(Base):
    __tablename__ = 'food_sources'
    __table_args__ = (UniqueConstraint('source_type', 'external_id', name='uq_food_sources_source_external'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    food_id: Mapped[int] = mapped_column(ForeignKey('foods.id', ondelete='CASCADE'), nullable=False)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, native_enum=False), nullable=False)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    external_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confidence_score: Mapped[float | None] = mapped_column(Numeric(5, 4))
    source_metadata: Mapped[dict | None] = mapped_column(JSON)
    raw_payload: Mapped[dict | None] = mapped_column(JSON)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    food: Mapped['Food'] = relationship(back_populates='sources')


class ImportJob(Base):
    __tablename__ = 'import_jobs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, native_enum=False), nullable=False, index=True)
    status: Mapped[ImportJobStatus] = mapped_column(Enum(ImportJobStatus, native_enum=False), nullable=False)
    total_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    request_payload: Mapped[dict | None] = mapped_column(JSON)
    logs: Mapped[str | None] = mapped_column(Text)
