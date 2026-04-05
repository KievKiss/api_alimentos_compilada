from html import unescape
import re
from decimal import Decimal
from urllib.parse import urljoin

import httpx

from backend.app.core.config import get_settings
from backend.app.models import FoodKind, SourceType
from backend.app.normalizers.nutrition import normalize_unit, parse_nutrient_value
from backend.app.normalizers.text import build_aliases, normalize_text
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.food_classifier import classify_food_kind
from backend.app.services.source_profiles import get_source_profile

RESULT_ROW_PATTERN = re.compile(
    r"<tr><td><a href='(?P<href>int_composicao_alimentos\.php[^']+)'>(?P<code>[^<]+)</a></td>"
    r"<td><a href='[^']+'>(?P<name>.*?)</a></td>"
    r"<td><a href='[^']+'>(?P<scientific>.*?)</a></td>"
    r"<td><a href='[^']+'>(?P<group>.*?)</a></td>"
    r"<td><a href='[^']*'>(?P<brand>.*?)</a></td></tr>",
    re.S,
)
TABLE_ROW_PATTERN = re.compile(r'<tr><td>(?P<component>.*?)</td><td>(?P<unit>.*?)</td><td>(?P<value>.*?)</td><td>(?P<household>.*?)</td></tr>', re.S)
SERVING_PATTERN = re.compile(r'(?P<amount>[0-9]+(?:[\.,][0-9]+)?)\s*(?P<unit>[a-zA-Z]+)')

TBCA_NUTRIENT_MAP = {
    ('energia', 'kcal'): 'calories',
    ('proteina', 'g'): 'protein',
    ('carboidrato disponivel', 'g'): 'carbs',
    ('carboidrato total', 'g'): 'carbs',
    ('lipidios', 'g'): 'fat',
    ('fibra alimentar', 'g'): 'fiber',
    ('acucar total', 'g'): 'sugar',
    ('sodio', 'mg'): 'sodium',
    ('acidos graxos saturados', 'g'): 'saturated_fat',
    ('acidos graxos trans', 'g'): 'trans_fat',
    ('colesterol', 'mg'): 'cholesterol',
    ('calcio', 'mg'): 'calcium',
    ('ferro', 'mg'): 'iron',
    ('potassio', 'mg'): 'potassium',
}


def _clean_html_text(value: str | None) -> str:
    if not value:
        return ''
    cleaned = re.sub(r'<[^>]+>', ' ', value)
    cleaned = unescape(cleaned)
    return re.sub(r'\s+', ' ', cleaned).strip()


class TBCAConnector:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.profile = get_source_profile(SourceType.tbca)
        self.client = httpx.Client(
            timeout=30.0,
            follow_redirects=True,
            headers={'User-Agent': self.settings.open_food_facts_user_agent},
        )
        self.search_url = urljoin(self.settings.tbca_base_url, '/base-dados/composicao_alimentos.php')
        self.base_detail_url = urljoin(self.settings.tbca_base_url, '/base-dados/')

    def search(self, query: str, *, page_size: int = 10, store_payload: bool = True) -> list[FoodIngestionPayload]:
        response = self.client.post(self.search_url, data={'produto': query, 'guarda': 'tomo1'})
        response.raise_for_status()
        matches = []
        for result in RESULT_ROW_PATTERN.finditer(response.text):
            row = {key: _clean_html_text(value) for key, value in result.groupdict().items()}
            row['href'] = result.group('href')
            matches.append(row)
        foods: list[FoodIngestionPayload] = []
        for match in matches[:page_size]:
            detail = self._fetch_detail(match['href'])
            if not detail:
                continue
            foods.append(self._build_payload(match, detail, store_payload=store_payload))
        return foods

    def _fetch_detail(self, href: str) -> dict | None:
        detail_url = urljoin(self.base_detail_url, href)
        response = self.client.get(detail_url)
        response.raise_for_status()
        html = response.text
        group = self._extract_field(html, 'Grupo')
        food_type = self._extract_field(html, 'Tipo de Alimento')
        brand = self._extract_field(html, 'Marca')
        description = self._extract_description(html)
        scientific_name = self._extract_field(html, 'Nome Cient?fico')
        serving_description = self._extract_household_header(html)
        nutrients, household_value = self._extract_table_data(html)
        return {
            'detail_url': detail_url,
            'group': _clean_html_text(group),
            'food_type': _clean_html_text(food_type),
            'brand': _clean_html_text(brand),
            'description': _clean_html_text(description),
            'scientific_name': _clean_html_text(scientific_name),
            'serving_description': serving_description,
            'household_value': household_value,
            'nutrients': nutrients,
        }

    def _extract_field(self, html: str, label: str) -> str | None:
        pattern = re.compile(fr'<strong>{label}:</strong>\s*(?P<value>.*?)(?:<br>|</h5>)', re.S)
        match = pattern.search(html)
        return match.group('value') if match else None

    def _extract_description(self, html: str) -> str | None:
        pattern = re.compile(r'<strong>Descri??o:</strong>\s*(?P<value>.*?)</h5>', re.S)
        match = pattern.search(html)
        return match.group('value') if match else None

    def _extract_household_header(self, html: str) -> str | None:
        pattern = re.compile(r'<th>Valor por 100g</th><th>(?P<value>.*?)</th>', re.S)
        match = pattern.search(html)
        return _clean_html_text(match.group('value')) if match else None

    def _extract_table_data(self, html: str) -> tuple[dict[str, Decimal | None], dict | None]:
        nutrients = {field: None for field in set(TBCA_NUTRIENT_MAP.values())}
        household_value = None
        for row in TABLE_ROW_PATTERN.finditer(html):
            component = normalize_text(_clean_html_text(row.group('component')))
            unit = normalize_unit(_clean_html_text(row.group('unit')))
            value_100g = parse_nutrient_value(_clean_html_text(row.group('value')))
            if household_value is None:
                household_value = {'description': _clean_html_text(row.group('household'))}
            field = TBCA_NUTRIENT_MAP.get((component, unit or ''))
            if field and nutrients.get(field) is None:
                nutrients[field] = value_100g
        return nutrients, household_value

    def _build_payload(self, match: dict, detail: dict, *, store_payload: bool) -> FoodIngestionPayload:
        name = match['name']
        food_kind = classify_food_kind(name, is_branded=bool(detail['brand']), category_name=detail['group'] or detail['food_type'])
        aliases = build_aliases(name, detail['scientific_name'], detail['description'])
        serving_description = detail['serving_description'] or 'Valor por 100 g'
        household_reference = self._parse_household_serving(serving_description)
        return FoodIngestionPayload(
            external_id=match['code'],
            source_id=match['code'],
            source_type=SourceType.tbca,
            source_name=self.profile.source_name,
            source_priority=self.profile.priority,
            confidence_score=self.profile.confidence_score,
            food_kind=food_kind,
            name=name,
            brand_name=detail['brand'] or None,
            category_name=detail['group'] or 'Alimentos brasileiros',
            subcategory=detail['food_type'] or None,
            description=detail['description'] or None,
            serving_description=serving_description,
            serving_size=household_reference[0] or Decimal('100.00'),
            serving_unit=household_reference[1] or 'g',
            calories=detail['nutrients'].get('calories'),
            protein=detail['nutrients'].get('protein'),
            carbs=detail['nutrients'].get('carbs'),
            fat=detail['nutrients'].get('fat'),
            fiber=detail['nutrients'].get('fiber'),
            sugar=detail['nutrients'].get('sugar'),
            sodium=detail['nutrients'].get('sodium'),
            saturated_fat=detail['nutrients'].get('saturated_fat'),
            trans_fat=detail['nutrients'].get('trans_fat'),
            cholesterol=detail['nutrients'].get('cholesterol'),
            calcium=detail['nutrients'].get('calcium'),
            iron=detail['nutrients'].get('iron'),
            potassium=detail['nutrients'].get('potassium'),
            is_generic=food_kind != FoodKind.industrialized,
            is_branded=food_kind == FoodKind.industrialized,
            language=self.profile.default_language,
            country=self.profile.default_country,
            aliases=aliases,
            source_metadata={
                'detail_url': detail['detail_url'],
                'scientific_name': detail['scientific_name'] or None,
                'food_type': detail['food_type'] or None,
                'household_measure': detail['household_value'],
                'license': 'CC BY-NC-ND 4.0',
                'license_note': 'Nao e permitida alteracao ou comercializacao sem observar as restricoes da TBCA.',
            },
            raw_payload={'search': match, 'detail': detail} if store_payload else None,
        )

    def _parse_household_serving(self, header: str | None) -> tuple[Decimal | None, str | None]:
        if not header:
            return None, None
        match = SERVING_PATTERN.search(header.replace(',', '.'))
        if not match:
            return None, None
        amount = Decimal(match.group('amount')).quantize(Decimal('0.01'))
        return amount, normalize_unit(match.group('unit'))
