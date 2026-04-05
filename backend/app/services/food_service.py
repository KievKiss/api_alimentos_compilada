from math import ceil

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException
from backend.app.models import Food, FoodAlias, FoodBarcode, SourceType
from backend.app.normalizers.barcode import validate_barcode
from backend.app.normalizers.text import normalize_text
from backend.app.repositories.food_repository import FoodRepository
from backend.app.schemas.foods import FoodCreate, FoodFilters, FoodUpdate
from backend.app.schemas.imports import TACOImportRequest, TBCAImportRequest, USDAImportRequest
from backend.app.schemas.ingestion import FoodIngestionPayload, IngestionBarcode
from backend.app.services.food_classifier import classify_food_kind
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.import_service import ImportService
from backend.app.services.search_language import resolve_search_localization
from backend.app.services.source_router import SourceRouterService
from backend.app.services.source_profiles import get_source_profile


class FoodService:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.repository = FoodRepository(db)
        self.ingestion_service = IngestionService(db)
        self.import_service = ImportService(db)
        self.source_router = SourceRouterService()

    def _meta(self, page: int, limit: int, total: int) -> dict[str, int]:
        return {'page': page, 'limit': limit, 'total': total, 'totalPages': ceil(total / limit) if total else 0}

    def _apply_localized_match_guard(self, foods, total: int, localized) -> tuple[list[Food], int]:
        if not localized.require_exact_local_match or total == 0:
            return foods, total
        anchored_matches = [
            food
            for food in foods
            if food.normalized_name == localized.normalized_query
            or food.normalized_name.startswith(f'{localized.normalized_query} ')
            or any(
                alias.normalized_alias == localized.normalized_query
                or alias.normalized_alias.startswith(f'{localized.normalized_query} ')
                for alias in food.aliases
            )
        ]
        if anchored_matches:
            return anchored_matches, len(anchored_matches)
        return [], 0

    def _search_local(
        self,
        query: str,
        page: int,
        limit: int,
        localized,
        *,
        include_source_types: set[SourceType] | None = None,
        exclude_source_types: set[SourceType] | None = None,
    ) -> tuple[list[Food], int]:
        foods, total = self.repository.search(
            query,
            page,
            limit,
            include_source_types=include_source_types,
            exclude_source_types=exclude_source_types,
        )
        return self._apply_localized_match_guard(foods, total, localized)

    def list_foods(self, page: int, limit: int):
        foods, total = self.repository.list_foods(page, limit)
        return foods, self._meta(page, limit, total)

    def search(self, query: str, page: int, limit: int, *, allow_fallback: bool = False):
        localized = resolve_search_localization(query)

        preferred_foods, preferred_total = self._search_local(
            query,
            page,
            limit,
            localized,
            exclude_source_types={SourceType.usda},
        )
        if preferred_total > 0:
            return preferred_foods, self._meta(page, limit, preferred_total)

        local_usda_foods, local_usda_total = self._search_local(
            query,
            page,
            limit,
            localized,
            include_source_types={SourceType.usda},
        )

        if not (allow_fallback or self.settings.allow_public_fallback):
            return local_usda_foods, self._meta(page, limit, local_usda_total)

        brazilian_query = localized.brazilian_query or query
        should_try_usda = False

        for source in self.source_router.choose_for_search(query):
            if source == SourceType.usda:
                should_try_usda = True
                continue
            try:
                if source == SourceType.open_food_facts:
                    self.import_service.search_open_food_facts_and_persist(query, page=1, page_size=min(limit, 20))
                elif source == SourceType.tbca:
                    self.import_service.import_tbca(TBCAImportRequest(query=brazilian_query, page_size=min(limit, 10)))
                elif source == SourceType.taco:
                    self.import_service.import_taco(TACOImportRequest(query=brazilian_query, page_size=min(limit, 10)))
            except Exception:
                continue

            preferred_foods, preferred_total = self._search_local(
                query,
                page,
                limit,
                localized,
                exclude_source_types={SourceType.usda},
            )
            if preferred_total > 0:
                return preferred_foods, self._meta(page, limit, preferred_total)

            local_usda_foods, local_usda_total = self._search_local(
                query,
                page,
                limit,
                localized,
                include_source_types={SourceType.usda},
            )

        if local_usda_total > 0:
            return local_usda_foods, self._meta(page, limit, local_usda_total)

        if should_try_usda:
            try:
                self.import_service.import_usda(
                    USDAImportRequest(
                        query=localized.usda_query or query,
                        page_number=1,
                        page_size=min(limit, 20),
                        data_type=list(localized.usda_data_types) or None,
                        localized_name=localized.display_name if localized.usda_query else None,
                        alias_hints=list(localized.alias_hints),
                    )
                )
            except Exception:
                pass

            local_usda_foods, local_usda_total = self._search_local(
                query,
                page,
                limit,
                localized,
                include_source_types={SourceType.usda},
            )
            if local_usda_total == 0 and localized.display_name:
                local_usda_foods, local_usda_total = self._search_local(
                    localized.display_name,
                    page,
                    limit,
                    localized,
                    include_source_types={SourceType.usda},
                )

        return local_usda_foods, self._meta(page, limit, local_usda_total)

    def autocomplete(self, query: str, limit: int):
        return self.repository.autocomplete(query, limit)

    def filters(self, filters: FoodFilters):
        foods, total = self.repository.filter_foods(**filters.model_dump())
        return foods, self._meta(filters.page, filters.limit, total)

    def get_or_404(self, food_id: int) -> Food:
        food = self.repository.get_by_id(food_id)
        if not food:
            raise AppException('Food not found.', code='food_not_found', status_code=404)
        return food

    def get_by_source(self, source_type: SourceType, external_id: str) -> Food:
        food = self.repository.get_by_source(source_type, external_id)
        if not food:
            raise AppException('Food not found for source.', code='food_not_found', status_code=404)
        return food

    def get_by_barcode(self, barcode: str, *, allow_fallback: bool = False) -> Food:
        normalized, _ = validate_barcode(barcode)
        local = self.repository.get_by_barcode(normalized)
        if local:
            return local
        if allow_fallback or self.settings.allow_public_fallback:
            fetched = self.import_service.fetch_open_food_facts_barcode(normalized)
            if fetched:
                return self.get_or_404(fetched.id)
        raise AppException('Barcode not found in local database.', code='barcode_not_found', status_code=404)

    def create_manual_food(self, payload: FoodCreate) -> Food:
        manual_slug = normalize_text(payload.name).replace(' ', '-')
        profile = get_source_profile(SourceType.manual)
        food_kind = payload.food_kind or classify_food_kind(payload.name, is_branded=payload.is_branded, category_name=payload.category_name)
        ingestion = FoodIngestionPayload(
            external_id=f'manual-{manual_slug}',
            source_id=f'manual-{manual_slug}',
            source_type=SourceType.manual,
            source_name=profile.source_name,
            source_priority=profile.priority,
            confidence_score=profile.confidence_score,
            food_kind=food_kind,
            name=payload.name,
            brand_name=payload.brand_name,
            category_name=payload.category_name,
            subcategory=payload.subcategory,
            description=payload.description,
            serving_description=payload.serving_description,
            serving_size=payload.serving_size,
            serving_unit=payload.serving_unit,
            calories=payload.calories,
            protein=payload.protein,
            carbs=payload.carbs,
            fat=payload.fat,
            fiber=payload.fiber,
            sugar=payload.sugar,
            sodium=payload.sodium,
            saturated_fat=payload.saturated_fat,
            trans_fat=payload.trans_fat,
            cholesterol=payload.cholesterol,
            calcium=payload.calcium,
            iron=payload.iron,
            potassium=payload.potassium,
            is_generic=payload.is_generic,
            is_branded=payload.is_branded,
            language=payload.language,
            country=payload.country,
            aliases=payload.aliases,
            barcodes=[IngestionBarcode(barcode=barcode, is_primary=index == 0) for index, barcode in enumerate(payload.barcodes)],
            source_metadata={'mode': 'manual'},
            raw_payload={'mode': 'manual'},
        )
        food, _ = self.ingestion_service.upsert_food(ingestion)
        return self.get_or_404(food.id)

    def update_food(self, food_id: int, payload: FoodUpdate) -> Food:
        food = self.get_or_404(food_id)
        values = payload.model_dump(exclude_unset=True)
        if 'name' in values and values['name']:
            food.name = values['name']
            food.normalized_name = normalize_text(values['name'])
        for field in ('subcategory', 'description', 'serving_description', 'serving_size', 'serving_unit', 'calories', 'protein', 'carbs', 'fat', 'fiber', 'sugar', 'sodium', 'saturated_fat', 'trans_fat', 'cholesterol', 'calcium', 'iron', 'potassium', 'is_generic', 'is_branded', 'food_kind', 'language', 'country', 'active'):
            if field in values:
                setattr(food, field, values[field])
        if 'brand_name' in values:
            food.brand = self.repository.get_or_create_brand(values['brand_name'])
        if 'category_name' in values:
            food.category = self.repository.get_or_create_category(values['category_name'])
        self.db.add(food)
        self.db.commit()
        self.db.refresh(food)
        return self.get_or_404(food.id)

    def soft_delete_food(self, food_id: int) -> Food:
        food = self.get_or_404(food_id)
        food.active = False
        self.db.add(food)
        self.db.commit()
        self.db.refresh(food)
        return food

    def add_barcode(self, food_id: int, barcode: str, is_primary: bool = True) -> Food:
        food = self.get_or_404(food_id)
        normalized, barcode_type = validate_barcode(barcode)
        existing = self.db.scalar(select(FoodBarcode).where(FoodBarcode.barcode == normalized))
        if existing and existing.food_id != food.id:
            raise AppException('Barcode already belongs to another food.', code='barcode_conflict', status_code=409)
        if not existing:
            self.db.add(FoodBarcode(food=food, barcode=normalized, barcode_type=barcode_type, source_type=SourceType.manual, source_id=str(food.id), is_primary=is_primary))
            self.db.commit()
        return self.get_or_404(food.id)

    def delete_barcode(self, food_id: int, barcode_id: int) -> Food:
        food = self.get_or_404(food_id)
        barcode = self.db.scalar(select(FoodBarcode).where(FoodBarcode.id == barcode_id, FoodBarcode.food_id == food.id))
        if not barcode:
            raise AppException('Barcode not found.', code='barcode_not_found', status_code=404)
        self.db.delete(barcode)
        self.db.commit()
        return self.get_or_404(food.id)

    def add_alias(self, food_id: int, alias: str) -> Food:
        food = self.get_or_404(food_id)
        normalized = normalize_text(alias)
        if not normalized:
            raise AppException('Alias cannot be empty.', code='invalid_alias')
        existing = self.db.scalar(select(FoodAlias).where(FoodAlias.food_id == food.id, FoodAlias.normalized_alias == normalized))
        if not existing:
            self.db.add(FoodAlias(food=food, alias=alias.strip(), normalized_alias=normalized))
            self.db.commit()
        return self.get_or_404(food.id)
