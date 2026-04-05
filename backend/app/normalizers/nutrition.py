import re
from decimal import Decimal

DECIMAL_FIX_PATTERN = re.compile(r'(?<=\d)\s*,\s*(?=\d)')



def to_decimal(value: object | None) -> Decimal | None:
    if value in (None, ''):
        return None
    try:
        if isinstance(value, str):
            cleaned = DECIMAL_FIX_PATTERN.sub('.', value.strip()).replace(',', '.')
            cleaned = cleaned.replace('?', '-')
        else:
            cleaned = str(value)
        return Decimal(cleaned).quantize(Decimal('0.01'))
    except Exception:
        return None



def parse_nutrient_value(value: object | None, *, trace_as_zero: bool = True) -> Decimal | None:
    if value in (None, ''):
        return None
    cleaned = str(value).strip()
    lowered = cleaned.lower()
    if lowered in {'na', 'n/a', '*'}:
        return None
    if lowered in {'tr', 'trace'}:
        return Decimal('0.00') if trace_as_zero else None
    cleaned = re.sub(r'(?<=\d)\s+[a-z]\b', '', cleaned)
    cleaned = cleaned.replace('?', 'u')
    cleaned = cleaned.replace('mcg', '')
    cleaned = cleaned.replace('mg', '')
    cleaned = cleaned.replace('kcal', '')
    cleaned = cleaned.replace('kj', '')
    cleaned = cleaned.strip()
    return to_decimal(cleaned)


UNIT_ALIASES = {
    'g': 'g',
    'gram': 'g',
    'grams': 'g',
    'gramas': 'g',
    'mg': 'mg',
    'mcg': 'mcg',
    'ug': 'mcg',
    '?g': 'mcg',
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
