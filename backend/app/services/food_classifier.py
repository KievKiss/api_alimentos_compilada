from backend.app.models import FoodKind
from backend.app.normalizers.text import normalize_text

PREPARATION_HINTS = {
    'cozido',
    'cozida',
    'refogado',
    'refogada',
    'assado',
    'assada',
    'frito',
    'frita',
    'grelhado',
    'grelhada',
    'ensopado',
    'ensopada',
    'molho',
    'sopa',
    'pure',
    'pur?',
    'farofa',
    'cuscuz',
}

INDUSTRIALIZED_HINTS = {
    'biscoito',
    'cookie',
    'cookies',
    'snack',
    'chips',
    'bar',
    'protein',
    'whey',
    'iogurte',
    'yogurt',
    'bebida',
    'refrigerante',
    'suplemento',
    'shake',
    'chocolate',
    'achocolatado',
    'cereal',
    'requeijao',
    'requeij?o',
}


def classify_food_kind(name: str, *, is_branded: bool = False, category_name: str | None = None) -> FoodKind:
    normalized = normalize_text(' '.join(part for part in [name, category_name] if part))
    tokens = set(normalized.split())
    if is_branded or tokens & INDUSTRIALIZED_HINTS:
        return FoodKind.industrialized
    if tokens & PREPARATION_HINTS:
        return FoodKind.culinary_preparation
    return FoodKind.generic
