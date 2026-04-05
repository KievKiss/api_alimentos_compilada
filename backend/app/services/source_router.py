from backend.app.models import SourceType
from backend.app.normalizers.text import looks_like_branded_query, looks_like_brazilian_query, normalize_text
from backend.app.services.search_language import resolve_search_localization

PORTUGUESE_GENERIC_HINTS = {
    'maca',
    'banana',
    'arroz',
    'feijao',
    'ovo',
    'frango',
    'carne',
    'brocolis',
    'aveia',
    'leite',
    'acucar',
    'mandioca',
}

ENGLISH_GENERIC_HINTS = {
    'apple',
    'banana',
    'rice',
    'bean',
    'beans',
    'egg',
    'chicken',
    'beef',
    'broccoli',
    'oat',
    'oats',
    'milk',
    'sugar',
    'cassava',
}


class SourceRouterService:
    def choose_for_barcode(self, barcode: str) -> SourceType:
        return SourceType.open_food_facts

    def choose_for_search(self, query: str) -> list[SourceType]:
        normalized = normalize_text(query)
        tokens = set(normalized.split())
        localized = resolve_search_localization(query)
        if any(char.isdigit() for char in query) or looks_like_branded_query(query):
            return [SourceType.open_food_facts, SourceType.tbca, SourceType.taco, SourceType.usda]
        if looks_like_brazilian_query(query):
            return [SourceType.tbca, SourceType.taco, SourceType.usda]
        if localized.usda_query or tokens & PORTUGUESE_GENERIC_HINTS:
            return [SourceType.tbca, SourceType.taco, SourceType.usda]
        if tokens & ENGLISH_GENERIC_HINTS:
            return [SourceType.tbca, SourceType.taco, SourceType.usda]
        return [SourceType.tbca, SourceType.taco, SourceType.usda, SourceType.open_food_facts]
