import re
from decimal import Decimal

import httpx

from backend.app.core.config import get_settings
from backend.app.models import SourceType
from backend.app.normalizers.nutrition import normalize_unit, to_decimal
from backend.app.normalizers.text import build_aliases
from backend.app.schemas.ingestion import FoodIngestionPayload, IngestionBarcode
from backend.app.services.food_classifier import classify_food_kind
from backend.app.services.source_profiles import get_source_profile

SERVING_PATTERN = re.compile(r'(?P<amount>[0-9]+(?:[\.,][0-9]+)?)\s*(?P<unit>[a-zA-Z]+)')


class OpenFoodFactsConnector:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.profile = get_source_profile(SourceType.open_food_facts)
        self.headers = {'User-Agent': self.settings.open_food_facts_user_agent}

    def fetch_by_barcode(self, barcode: str, *, store_payload: bool = True) -> FoodIngestionPayload | None:
        url = f"{self.settings.open_food_facts_base_url}/api/v2/product/{barcode}.json"
        response = httpx.get(url, headers=self.headers, timeout=20.0)
        response.raise_for_status()
        payload = response.json()
        product = payload.get('product')
        if payload.get('status') != 1 or not product:
            return None
        return self._map_product(product, barcode=barcode, store_payload=store_payload)

    def search(self, query: str, *, page: int = 1, page_size: int = 20, store_payload: bool = True) -> list[FoodIngestionPayload]:
        url = f"{self.settings.open_food_facts_base_url}/cgi/search.pl"
        params = {
            'search_terms': query,
            'search_simple': 1,
            'action': 'process',
            'json': 1,
            'page': page,
            'page_size': page_size,
        }
        response = httpx.get(url, params=params, headers=self.headers, timeout=25.0)
        response.raise_for_status()
        products = response.json().get('products', [])
        items: list[FoodIngestionPayload] = []
        for product in products:
            mapped = self._map_product(product, barcode=product.get('code'), store_payload=store_payload)
            if mapped:
                items.append(mapped)
        return items

    def _map_product(self, product: dict, *, barcode: str | None, store_payload: bool) -> FoodIngestionPayload | None:
        name = product.get('product_name') or product.get('product_name_en') or product.get('generic_name')
        if not name:
            return None
        nutriments = product.get('nutriments', {})
        serving_size, serving_unit = self._parse_serving(product.get('serving_size'))
        aliases = build_aliases(product.get('generic_name'), product.get('abbreviated_product_name'))
        brand_name = str(product.get('brands')).split(',')[0].strip() if product.get('brands') else None
        category_name = str(product['categories_tags'][-1]).replace('en:', '').replace('-', ' ').strip() if product.get('categories_tags') else None
        country = str(product['countries_tags'][0]).replace('en:', '').upper() if product.get('countries_tags') else None
        barcodes = [IngestionBarcode(barcode=str(barcode), is_primary=True)] if barcode else []
        food_kind = classify_food_kind(name, is_branded=True, category_name=category_name)
        return FoodIngestionPayload(
            external_id=str(product.get('id') or barcode or name),
            source_id=str(product.get('_id') or barcode or product.get('id') or name),
            source_type=SourceType.open_food_facts,
            source_name=self.profile.source_name,
            source_priority=self.profile.priority,
            confidence_score=self.profile.confidence_score,
            food_kind=food_kind,
            name=name,
            brand_name=brand_name,
            category_name=category_name,
            subcategory=product.get('pnns_groups_2'),
            description=product.get('generic_name') or product.get('ingredients_text'),
            serving_description=product.get('serving_size') or '100 g / ml',
            serving_size=serving_size,
            serving_unit=serving_unit,
            calories=to_decimal(nutriments.get('energy-kcal_serving') or nutriments.get('energy-kcal_100g')),
            protein=to_decimal(nutriments.get('proteins_serving') or nutriments.get('proteins_100g')),
            carbs=to_decimal(nutriments.get('carbohydrates_serving') or nutriments.get('carbohydrates_100g')),
            fat=to_decimal(nutriments.get('fat_serving') or nutriments.get('fat_100g')),
            fiber=to_decimal(nutriments.get('fiber_serving') or nutriments.get('fiber_100g')),
            sugar=to_decimal(nutriments.get('sugars_serving') or nutriments.get('sugars_100g')),
            sodium=to_decimal(nutriments.get('sodium_serving') or nutriments.get('sodium_100g')),
            saturated_fat=to_decimal(nutriments.get('saturated-fat_serving') or nutriments.get('saturated-fat_100g')),
            trans_fat=to_decimal(nutriments.get('trans-fat_serving') or nutriments.get('trans-fat_100g')),
            cholesterol=to_decimal(nutriments.get('cholesterol_serving') or nutriments.get('cholesterol_100g')),
            calcium=to_decimal(nutriments.get('calcium_serving') or nutriments.get('calcium_100g')),
            iron=to_decimal(nutriments.get('iron_serving') or nutriments.get('iron_100g')),
            potassium=to_decimal(nutriments.get('potassium_serving') or nutriments.get('potassium_100g')),
            is_generic=False,
            is_branded=True,
            language=product.get('lang') or self.settings.default_language,
            country=country,
            aliases=aliases,
            barcodes=barcodes,
            source_metadata={
                'source_url': f"{self.settings.open_food_facts_base_url}/product/{barcode}" if barcode else None,
                'countries_tags': product.get('countries_tags') or [],
                'product_quantity': product.get('quantity'),
            },
            raw_payload=product if store_payload else None,
        )

    def _parse_serving(self, raw_serving: str | None) -> tuple[Decimal | None, str | None]:
        if not raw_serving:
            return None, None
        match = SERVING_PATTERN.search(raw_serving.replace(',', '.'))
        if not match:
            return None, None
        amount = Decimal(match.group('amount'))
        unit = normalize_unit(match.group('unit'))
        return amount.quantize(Decimal('0.01')), unit
