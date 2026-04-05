from decimal import Decimal

import httpx

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException
from backend.app.models import SourceType
from backend.app.normalizers.nutrition import normalize_unit, to_decimal
from backend.app.normalizers.text import build_aliases
from backend.app.schemas.ingestion import FoodIngestionPayload, IngestionBarcode

NUTRIENT_MAP = {
    '208': 'calories',
    '203': 'protein',
    '205': 'carbs',
    '204': 'fat',
    '291': 'fiber',
    '269': 'sugar',
    '307': 'sodium',
    '606': 'saturated_fat',
    '605': 'trans_fat',
    '601': 'cholesterol',
    '301': 'calcium',
    '303': 'iron',
    '306': 'potassium',
}
GENERIC_DATA_TYPES = {'foundation', 'sr legacy', 'survey (fndds)'}


class USDAConnector:
    def __init__(self) -> None:
        self.settings = get_settings()
        if not self.settings.usda_api_key:
            raise AppException('USDA_API_KEY is required to use USDA ingestion.', code='missing_usda_api_key')

    def search(self, query: str, *, page_number: int = 1, page_size: int = 20, data_type: list[str] | None = None, store_payload: bool = True) -> list[FoodIngestionPayload]:
        url = f'{self.settings.usda_base_url}/foods/search'
        payload = {'query': query, 'pageNumber': page_number, 'pageSize': page_size}
        if data_type:
            payload['dataType'] = data_type
        response = httpx.post(url, params={'api_key': self.settings.usda_api_key}, json=payload, timeout=25.0)
        response.raise_for_status()
        items = response.json().get('foods', [])
        return [self._map_food(item, store_payload=store_payload) for item in items if item.get('description')]

    def _map_food(self, item: dict, *, store_payload: bool) -> FoodIngestionPayload:
        nutrient_values: dict[str, Decimal | None] = {field: None for field in NUTRIENT_MAP.values()}
        for nutrient in item.get('foodNutrients', []):
            field_name = NUTRIENT_MAP.get(str(nutrient.get('nutrientNumber') or ''))
            if field_name:
                nutrient_values[field_name] = to_decimal(nutrient.get('value'))
        gtin = str(item.get('gtinUpc')).strip() if item.get('gtinUpc') else ''
        data_type = str(item.get('dataType') or '').lower()
        is_branded = 'branded' in data_type
        aliases = build_aliases(item.get('lowercaseDescription'), item.get('additionalDescriptions'))
        return FoodIngestionPayload(
            external_id=str(item.get('fdcId')),
            source_id=str(item.get('fdcId')),
            source_type=SourceType.usda,
            name=item['description'],
            brand_name=item.get('brandOwner') if is_branded else None,
            category_name=item.get('foodCategory') or item.get('foodCategoryName'),
            subcategory=item.get('foodClass'),
            description=item.get('additionalDescriptions'),
            serving_size=to_decimal(item.get('servingSize')),
            serving_unit=normalize_unit(item.get('servingSizeUnit')),
            calories=nutrient_values['calories'],
            protein=nutrient_values['protein'],
            carbs=nutrient_values['carbs'],
            fat=nutrient_values['fat'],
            fiber=nutrient_values['fiber'],
            sugar=nutrient_values['sugar'],
            sodium=nutrient_values['sodium'],
            saturated_fat=nutrient_values['saturated_fat'],
            trans_fat=nutrient_values['trans_fat'],
            cholesterol=nutrient_values['cholesterol'],
            calcium=nutrient_values['calcium'],
            iron=nutrient_values['iron'],
            potassium=nutrient_values['potassium'],
            is_generic=not is_branded or data_type in GENERIC_DATA_TYPES,
            is_branded=is_branded,
            language='en-US',
            country='US',
            aliases=aliases,
            barcodes=[IngestionBarcode(barcode=gtin, is_primary=True)] if gtin else [],
            raw_payload=item if store_payload else None,
        )
