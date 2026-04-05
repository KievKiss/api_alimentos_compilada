from decimal import Decimal

from sqlalchemy import case, func, literal, or_, select
from sqlalchemy.orm import Session, joinedload

from backend.app.models import Brand, Category, Food, FoodAlias, FoodBarcode, FoodSource, SourceType
from backend.app.normalizers.text import normalize_text


class FoodRepository:
    def __init__(self, db: Session):
        self.db = db

    def _base_food_query(self):
        return (
            select(Food)
            .options(
                joinedload(Food.brand),
                joinedload(Food.category),
                joinedload(Food.aliases),
                joinedload(Food.barcodes),
                joinedload(Food.sources),
            )
            .where(Food.active.is_(True))
        )

    def list_foods(self, page: int, limit: int) -> tuple[list[Food], int]:
        total = self.db.scalar(select(func.count()).select_from(Food).where(Food.active.is_(True))) or 0
        stmt = self._base_food_query().order_by(Food.name.asc()).offset((page - 1) * limit).limit(limit)
        return list(self.db.scalars(stmt).unique()), total

    def get_by_id(self, food_id: int) -> Food | None:
        return self.db.scalar(self._base_food_query().where(Food.id == food_id))

    def get_by_source(self, source_type: SourceType, external_id: str) -> Food | None:
        stmt = self._base_food_query().join(FoodSource).where(
            FoodSource.source_type == source_type,
            FoodSource.external_id == external_id,
        )
        return self.db.scalar(stmt)

    def get_by_barcode(self, barcode: str) -> Food | None:
        stmt = self._base_food_query().join(FoodBarcode).where(FoodBarcode.barcode == barcode)
        return self.db.scalar(stmt)

    def search(self, query: str, page: int, limit: int) -> tuple[list[Food], int]:
        normalized = normalize_text(query)
        if not normalized:
            return [], 0
        alias_similarity = func.coalesce(func.max(func.similarity(FoodAlias.normalized_alias, normalized)), 0)
        name_similarity = func.coalesce(func.similarity(Food.normalized_name, normalized), 0)
        relevance = func.greatest(
            name_similarity,
            alias_similarity,
            case((Food.normalized_name.like(f'{normalized}%'), 1.2), else_=literal(0.0)),
        )
        count_stmt = (
            select(func.count(func.distinct(Food.id)))
            .select_from(Food)
            .outerjoin(FoodAlias)
            .where(
                Food.active.is_(True),
                or_(
                    Food.normalized_name.like(f'%{normalized}%'),
                    FoodAlias.normalized_alias.like(f'%{normalized}%'),
                    func.similarity(Food.normalized_name, normalized) > 0.2,
                    func.similarity(FoodAlias.normalized_alias, normalized) > 0.2,
                ),
            )
        )
        total = self.db.scalar(count_stmt) or 0
        stmt = (
            self._base_food_query()
            .outerjoin(FoodAlias)
            .where(
                or_(
                    Food.normalized_name.like(f'%{normalized}%'),
                    FoodAlias.normalized_alias.like(f'%{normalized}%'),
                    func.similarity(Food.normalized_name, normalized) > 0.2,
                    func.similarity(FoodAlias.normalized_alias, normalized) > 0.2,
                )
            )
            .group_by(Food.id)
            .order_by(relevance.desc(), Food.name.asc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique()), total

    def autocomplete(self, query: str, limit: int) -> list[Food]:
        normalized = normalize_text(query)
        if not normalized:
            return []
        stmt = (
            self._base_food_query()
            .where(
                or_(
                    Food.normalized_name.like(f'{normalized}%'),
                    Food.normalized_name.like(f'% {normalized}%'),
                )
            )
            .order_by(
                case((Food.normalized_name.like(f'{normalized}%'), 0), else_=1),
                Food.name.asc(),
            )
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique())

    def filter_foods(
        self,
        *,
        page: int,
        limit: int,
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
    ) -> tuple[list[Food], int]:
        conditions = [Food.active.is_(True)]
        if min_calories is not None:
            conditions.append(Food.calories >= min_calories)
        if max_calories is not None:
            conditions.append(Food.calories <= max_calories)
        if min_protein is not None:
            conditions.append(Food.protein >= min_protein)
        if max_protein is not None:
            conditions.append(Food.protein <= max_protein)
        if min_carbs is not None:
            conditions.append(Food.carbs >= min_carbs)
        if max_carbs is not None:
            conditions.append(Food.carbs <= max_carbs)
        if min_fat is not None:
            conditions.append(Food.fat >= min_fat)
        if max_fat is not None:
            conditions.append(Food.fat <= max_fat)
        if is_generic is not None:
            conditions.append(Food.is_generic.is_(is_generic))
        if is_branded is not None:
            conditions.append(Food.is_branded.is_(is_branded))
        stmt = self._base_food_query().outerjoin(Brand).outerjoin(Category).where(*conditions)
        if category:
            stmt = stmt.where(Category.normalized_name == normalize_text(category))
        if brand:
            stmt = stmt.where(Brand.normalized_name == normalize_text(brand))
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = stmt.order_by(Food.name.asc()).offset((page - 1) * limit).limit(limit)
        foods = list(self.db.scalars(stmt).unique())
        return foods, total

    def get_or_create_brand(self, name: str | None) -> Brand | None:
        if not name:
            return None
        normalized = normalize_text(name)
        brand = self.db.scalar(select(Brand).where(Brand.normalized_name == normalized))
        if brand:
            return brand
        brand = Brand(name=name.strip(), normalized_name=normalized)
        self.db.add(brand)
        self.db.flush()
        return brand

    def get_or_create_category(self, name: str | None) -> Category | None:
        if not name:
            return None
        normalized = normalize_text(name)
        category = self.db.scalar(select(Category).where(Category.normalized_name == normalized, Category.parent_id.is_(None)))
        if category:
            return category
        category = Category(name=name.strip(), normalized_name=normalized)
        self.db.add(category)
        self.db.flush()
        return category

    def get_by_source_identity(self, source_type: SourceType, external_id: str) -> Food | None:
        stmt = (
            select(Food)
            .options(joinedload(Food.brand), joinedload(Food.category), joinedload(Food.aliases), joinedload(Food.barcodes), joinedload(Food.sources))
            .join(FoodSource)
            .where(FoodSource.source_type == source_type, FoodSource.external_id == external_id)
        )
        return self.db.scalar(stmt)

    def find_duplicate_candidate(
        self,
        *,
        normalized_name: str,
        brand_id: int | None,
        serving_size: Decimal | None,
        category_id: int | None,
        barcode: str | None,
    ) -> Food | None:
        if barcode:
            by_barcode = self.get_by_barcode(barcode)
            if by_barcode:
                return by_barcode
        stmt = select(Food).where(Food.normalized_name == normalized_name, Food.brand_id == brand_id, Food.category_id == category_id)
        if serving_size is None:
            stmt = stmt.where(Food.serving_size.is_(None))
        else:
            stmt = stmt.where(Food.serving_size == serving_size)
        return self.db.scalar(stmt)
