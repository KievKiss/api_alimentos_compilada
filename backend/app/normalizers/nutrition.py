from decimal import Decimal


def to_decimal(value: object | None) -> Decimal | None:
    if value in (None, ''):
        return None
    try:
        return Decimal(str(value)).quantize(Decimal('0.01'))
    except Exception:
        return None


UNIT_ALIASES = {
    'g': 'g',
    'gram': 'g',
    'grams': 'g',
    'gramas': 'g',
    'ml': 'ml',
    'milliliter': 'ml',
    'milliliters': 'ml',
    'millilitro': 'ml',
    'millilitros': 'ml',
    'oz': 'oz',
    'unit': 'unit',
    'serving': 'serving',
    'portion': 'serving',
    'porcao': 'serving',
    'por??o': 'serving',
}


def normalize_unit(value: str | None) -> str | None:
    if not value:
        return None
    return UNIT_ALIASES.get(value.strip().lower(), value.strip().lower())
