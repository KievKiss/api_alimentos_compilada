import re
import unicodedata

TOKEN_PATTERN = re.compile(r'[^a-z0-9\s]+')
MULTISPACE_PATTERN = re.compile(r'\s+')


COMMON_REPLACEMENTS = {
    'zero': '0',
    'sugars': 'sugar',
    'proteins': 'protein',
    'carbohydrates': 'carb',
    'carboidratos': 'carb',
    'proteinas': 'protein',
    'prote?nas': 'protein',
}


def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize('NFKD', value)
    return ''.join(ch for ch in normalized if not unicodedata.combining(ch))


def normalize_text(value: str | None) -> str:
    if not value:
        return ''
    lowered = strip_accents(value).lower().strip()
    lowered = TOKEN_PATTERN.sub(' ', lowered)
    lowered = MULTISPACE_PATTERN.sub(' ', lowered)
    tokens = []
    for token in lowered.split(' '):
        if not token:
            continue
        replacement = COMMON_REPLACEMENTS.get(token, token)
        if replacement.endswith('es') and len(replacement) > 4:
            replacement = replacement[:-2]
        elif replacement.endswith('s') and len(replacement) > 3:
            replacement = replacement[:-1]
        tokens.append(replacement)
    return ' '.join(tokens).strip()


def build_aliases(*values: str | None) -> list[str]:
    aliases: list[str] = []
    seen: set[str] = set()
    for value in values:
        cleaned = (value or '').strip()
        normalized = normalize_text(cleaned)
        if cleaned and normalized and normalized not in seen:
            aliases.append(cleaned)
            seen.add(normalized)
    return aliases
