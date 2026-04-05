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

BRAZILIAN_ALIAS_GROUPS = [
    {'mandioca', 'aipim', 'macaxeira'},
    {'mexerica', 'bergamota', 'tangerina'},
    {'abobora cabotia', 'cabotia', 'caboti?', 'kabocha'},
    {'carne moida', 'patinho moido'},
    {'pao frances', 'pao de sal', 'cacetinho'},
    {'abobora moranga', 'moranga'},
    {'jerimum', 'abobora'},
    {'aipim frito', 'mandioca frita', 'macaxeira frita'},
    {'aipim cozido', 'mandioca cozida', 'macaxeira cozida'},
    {'cuscuz nordestino', 'cuscuz de milho', 'cuscuz'},
    {'queijo minas', 'queijo minas frescal'},
    {'acai', 'a?a?'},
]

BRAZILIAN_COMMON_TOKENS = {
    'arroz',
    'feijao',
    'feij?o',
    'carioca',
    'mandioca',
    'aipim',
    'macaxeira',
    'cuscuz',
    'farofa',
    'requeijao',
    'requeij?o',
    'minas',
    'acai',
    'a?a?',
    'cabotia',
    'caboti?',
    'mexerica',
    'bergamota',
    'tangerina',
    'jerimum',
    'cacetinho',
}

BRANDED_TOKENS = {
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
    'barra',
    'biscoito',
    'refrigerante',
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



def expand_regional_aliases(value: str | None) -> list[str]:
    normalized = normalize_text(value)
    if not normalized:
        return []
    aliases: set[str] = set()
    for group in BRAZILIAN_ALIAS_GROUPS:
        if normalized in {normalize_text(item) for item in group}:
            aliases.update(group)
    return sorted({alias for alias in aliases if normalize_text(alias) != normalized})



def build_aliases(*values: str | None) -> list[str]:
    aliases: list[str] = []
    seen: set[str] = set()
    for value in values:
        cleaned = (value or '').strip()
        normalized = normalize_text(cleaned)
        if cleaned and normalized and normalized not in seen:
            aliases.append(cleaned)
            seen.add(normalized)
        for regional in expand_regional_aliases(cleaned):
            regional_normalized = normalize_text(regional)
            if regional_normalized and regional_normalized not in seen:
                aliases.append(regional)
                seen.add(regional_normalized)
    return aliases



def looks_like_brazilian_query(value: str | None) -> bool:
    normalized = normalize_text(value)
    if not normalized:
        return False
    tokens = set(normalized.split())
    return bool(tokens & {normalize_text(token) for token in BRAZILIAN_COMMON_TOKENS})



def looks_like_branded_query(value: str | None) -> bool:
    normalized = normalize_text(value)
    if not normalized:
        return False
    tokens = set(normalized.split())
    return bool(tokens & {normalize_text(token) for token in BRANDED_TOKENS})
