from decimal import Decimal

from sqlalchemy import case, func, literal, or_, select
from sqlalchemy.orm import Session, joinedload

from backend.app.models import Brand, Category, Food, FoodAlias, FoodBarcode, FoodKind, FoodSource, SourceType
from backend.app.normalizers.text import normalize_text


class FoodRepository:
    def __init__(self, db: Session):
        self.db = db

    def _whole_token_match(self, column, normalized: str):
        return or_(
            column == normalized,
            column.like(f'{normalized} %'),
            column.like(f'% {normalized} %'),
            column.like(f'% {normalized}'),
        )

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
        stmt = self._base_food_query().order_by(Food.source_priority.desc(), Food.name.asc()).offset((page - 1) * limit).limit(limit)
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

    def search(
        self,
        query: str,
        page: int,
        limit: int,
        *,
        include_source_types: set[SourceType] | None = None,
        exclude_source_types: set[SourceType] | None = None,
    ) -> tuple[list[Food], int]:
        normalized = normalize_text(query)
        if not normalized:
            return [], 0
        short_single_token = ' ' not in normalized and len(normalized) <= 4
        allow_phrase_contains = ' ' in normalized or len(normalized) >= 5
        similarity_threshold = 0.5 if short_single_token else 0.32 if len(normalized) <= 7 else 0.24

        exact_name_match = Food.normalized_name == normalized
        exact_alias_match = FoodAlias.normalized_alias == normalized
        whole_name_match = self._whole_token_match(Food.normalized_name, normalized)
        whole_alias_match = self._whole_token_match(FoodAlias.normalized_alias, normalized)
        name_similarity_score = func.similarity(Food.normalized_name, normalized)
        alias_similarity_score = func.similarity(FoodAlias.normalized_alias, normalized)

        match_clauses = [
            whole_name_match,
            whole_alias_match,
            name_similarity_score > similarity_threshold,
            alias_similarity_score > similarity_threshold,
        ]
        if allow_phrase_contains:
            match_clauses.extend(
                [
                    Food.normalized_name.like(f'%{normalized}%'),
                    FoodAlias.normalized_alias.like(f'%{normalized}%'),
                ]
            )

        name_exact = func.max(case((exact_name_match, 4.0), else_=literal(0.0)))
        alias_exact = func.max(case((exact_alias_match, 3.8), else_=literal(0.0)))
        name_whole = func.max(case((whole_name_match, 3.1), else_=literal(0.0)))
        alias_whole = func.max(case((whole_alias_match, 2.9), else_=literal(0.0)))
        if allow_phrase_contains:
            name_phrase = func.max(case((Food.normalized_name.like(f'%{normalized}%'), 1.8), else_=literal(0.0)))
            alias_phrase = func.max(case((FoodAlias.normalized_alias.like(f'%{normalized}%'), 1.6), else_=literal(0.0)))
        else:
            name_phrase = literal(0.0)
            alias_phrase = literal(0.0)
        name_similarity = func.max(case((name_similarity_score > similarity_threshold, name_similarity_score), else_=literal(0.0)))
        alias_similarity = func.max(case((alias_similarity_score > similarity_threshold, alias_similarity_score), else_=literal(0.0)))
        relevance = func.greatest(name_exact, alias_exact, name_whole, alias_whole, name_phrase, alias_phrase, name_similarity, alias_similarity)

        conditions = [Food.active.is_(True), or_(*match_clauses)]
        if include_source_types:
            conditions.append(Food.source_type.in_(tuple(include_source_types)))
        if exclude_source_types:
            conditions.append(Food.source_type.notin_(tuple(exclude_source_types)))

        search_subquery = (
            select(Food.id.label('food_id'), relevance.label('relevance'))
            .select_from(Food)
            .outerjoin(FoodAlias)
            .where(*conditions)
            .group_by(Food.id)
            .subquery()
        )
        total = self.db.scalar(select(func.count()).select_from(search_subquery)) or 0
        stmt = (
            self._base_food_query()
            .join(search_subquery, Food.id == search_subquery.c.food_id)
            .order_by(
                search_subquery.c.relevance.desc(),
                Food.source_priority.desc(),
                Food.confidence_score.desc().nullslast(),
                Food.name.asc(),
            )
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
                Food.source_priority.desc(),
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
        food_kind: FoodKind | None = None,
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
        if food_kind is not None:
            conditions.append(Food.food_kind == food_kind)
        stmt = self._base_food_query().outerjoin(Brand).outerjoin(Category).where(*conditions)
        if category:
            stmt = stmt.where(Category.normalized_name == normalize_text(category))
        if brand:
            stmt = stmt.where(Brand.normalized_name == normalize_text(brand))
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = stmt.order_by(Food.source_priority.desc(), Food.name.asc()).offset((page - 1) * limit).limit(limit)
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
