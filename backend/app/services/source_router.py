from backend.app.models import SourceType
from backend.app.normalizers.text import normalize_text

BRANDED_HINTS = {
    'bar',
    'protein',
    'whey',
    'cookie',
    'cookies',
    'snack',
    'chips',
    'chip',
    'soda',
    'cola',
    'energy',
    'drink',
    'yogurt',
    'iogurte',
    'shake',
    'supplement',
    'suplemento',
    'chocolate',
    'biscuit',
    'cereal',
}

GENERIC_HINTS = {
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
    'maca',
    'arroz',
    'feijao',
    'ovo',
    'frango',
    'carne',
    'brocolis',
    'aveia',
    'leite',
}


class SourceRouterService:
    def choose_for_barcode(self, barcode: str) -> SourceType:
        return SourceType.open_food_facts

    def choose_for_search(self, query: str) -> SourceType:
        normalized = normalize_text(query)
        tokens = set(normalized.split())
        if tokens & BRANDED_HINTS:
            return SourceType.open_food_facts
        if tokens & GENERIC_HINTS:
            return SourceType.usda
        if any(char.isdigit() for char in query):
            return SourceType.open_food_facts
        return SourceType.usda
