from dataclasses import dataclass

from backend.app.normalizers.text import normalize_text

USDA_GENERIC_DATA_TYPES = ('Foundation', 'SR Legacy', 'Survey (FNDDS)')


@dataclass(frozen=True)
class SearchLocalizationDefinition:
    display_name: str
    usda_query: str | None = None
    alias_hints: tuple[str, ...] = ()
    brazilian_query: str | None = None
    usda_data_types: tuple[str, ...] = USDA_GENERIC_DATA_TYPES
    require_exact_local_match: bool = False


@dataclass(frozen=True)
class SearchLocalization:
    normalized_query: str
    display_name: str | None = None
    alias_hints: tuple[str, ...] = ()
    brazilian_query: str | None = None
    usda_query: str | None = None
    usda_data_types: tuple[str, ...] = ()
    require_exact_local_match: bool = False


SEARCH_LOCALIZATION_DEFINITIONS: dict[str, SearchLocalizationDefinition] = {
    'maca': SearchLocalizationDefinition(
        display_name='Maca',
        usda_query='apple',
        alias_hints=('maca', 'ma?a', 'ma??', 'maca fruta'),
        require_exact_local_match=True,
    ),
    'banana': SearchLocalizationDefinition(
        display_name='Banana',
        usda_query='banana',
        alias_hints=('banana',),
    ),
    'feijao': SearchLocalizationDefinition(
        display_name='Feijao',
        usda_query='beans',
        alias_hints=('feijao', 'feij?o'),
    ),
    'feijao carioca cozido': SearchLocalizationDefinition(
        display_name='Feijao carioca cozido',
        usda_query='carioca beans cooked',
        alias_hints=('feijao carioca cozido', 'feij?o carioca cozido'),
    ),
    'arroz branco cozido': SearchLocalizationDefinition(
        display_name='Arroz branco cozido',
        usda_query='white rice cooked',
        alias_hints=('arroz branco cozido',),
    ),
    'aveia': SearchLocalizationDefinition(
        display_name='Aveia',
        usda_query='oats',
        alias_hints=('aveia',),
    ),
    'leite': SearchLocalizationDefinition(
        display_name='Leite',
        usda_query='milk',
        alias_hints=('leite',),
    ),
    'ovo': SearchLocalizationDefinition(
        display_name='Ovo',
        usda_query='egg',
        alias_hints=('ovo',),
    ),
    'frango': SearchLocalizationDefinition(
        display_name='Frango',
        usda_query='chicken',
        alias_hints=('frango',),
    ),
    'brocoli': SearchLocalizationDefinition(
        display_name='Brocolis',
        usda_query='broccoli',
        alias_hints=('brocolis', 'br?colis'),
    ),
    'acucar': SearchLocalizationDefinition(
        display_name='Acucar',
        usda_query='sugar',
        alias_hints=('acucar', 'a?ucar'),
    ),
    'mandioca': SearchLocalizationDefinition(
        display_name='Mandioca',
        usda_query='cassava',
        alias_hints=('mandioca', 'aipim', 'macaxeira'),
    ),
}


def resolve_search_localization(query: str | None) -> SearchLocalization:
    raw_query = (query or '').strip()
    normalized_query = normalize_text(raw_query)
    definition = SEARCH_LOCALIZATION_DEFINITIONS.get(normalized_query)
    if not definition:
        return SearchLocalization(
            normalized_query=normalized_query,
            display_name=raw_query or None,
            alias_hints=tuple(item for item in (raw_query,) if item),
            brazilian_query=raw_query or None,
            require_exact_local_match=False,
        )
    alias_hints: list[str] = []
    for candidate in (raw_query, definition.display_name, *(definition.alias_hints or ())):
        cleaned = (candidate or '').strip()
        if cleaned and cleaned not in alias_hints:
            alias_hints.append(cleaned)
    return SearchLocalization(
        normalized_query=normalized_query,
        display_name=definition.display_name,
        alias_hints=tuple(alias_hints),
        brazilian_query=definition.brazilian_query or definition.display_name or raw_query or None,
        usda_query=definition.usda_query,
        usda_data_types=definition.usda_data_types,
        require_exact_local_match=definition.require_exact_local_match,
    )
