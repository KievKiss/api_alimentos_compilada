from functools import lru_cache
from io import BytesIO
import re

import httpx
from pypdf import PdfReader
from rapidfuzz import fuzz

from backend.app.core.config import get_settings
from backend.app.models import FoodKind, SourceType
from backend.app.normalizers.nutrition import parse_nutrient_value
from backend.app.normalizers.text import build_aliases, normalize_text, strip_accents
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.food_classifier import classify_food_kind
from backend.app.services.source_profiles import get_source_profile

FIRST_HALF_FIELDS = [
    'humidity',
    'calories',
    'energy_kj',
    'protein',
    'fat',
    'cholesterol',
    'carbs',
    'fiber',
    'ash',
    'calcium',
    'magnesium',
]
SECOND_HALF_FIELDS = [
    'manganese',
    'phosphorus',
    'iron',
    'sodium',
    'potassium',
    'copper',
    'zinc',
]
TABLE_TWO_TITLE = 'Tabela 2:'
FIRST_HALF_MARKER = 'Umidade Energia Proteina'
SECOND_HALF_MARKER = 'Manganes Fosforo Ferro Sodio Potassio'
VALUE_TOKEN = r'(?:NA|Tr|\*|\d+(?:,\d+)?)'
FIRST_HALF_RECORD_PATTERN = re.compile(
    rf'(?P<code>\d+)\s+(?P<description>.*?)\s+(?P<values>(?:{VALUE_TOKEN}\s+){{10}}{VALUE_TOKEN})(?=\s+\d+\s+|$)'
)
SECOND_HALF_RECORD_PATTERN = re.compile(
    rf'(?P<code>\d+)\s+(?P<values>(?:{VALUE_TOKEN}\s+){{6}}{VALUE_TOKEN})'
)


def _normalize_extracted_text(text: str) -> str:
    cleaned = text.replace('T r', 'Tr').replace('N A', 'NA')
    cleaned = re.sub(r'(\d)\s+,\s+(\d)', r'\1,\2', cleaned)
    cleaned = re.sub(r'(?<=\d)\s+([a-z])\b', '', cleaned)
    cleaned = cleaned.replace('\n', ' ')
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned.strip()


@lru_cache(maxsize=1)
def _load_taco_entries(pdf_url: str) -> dict[str, dict]:
    settings = get_settings()
    response = httpx.get(pdf_url, timeout=60.0, follow_redirects=True, headers={'User-Agent': settings.open_food_facts_user_agent})
    response.raise_for_status()
    reader = PdfReader(BytesIO(response.content))
    entries: dict[str, dict] = {}
    started = False
    for page in reader.pages:
        raw_text = page.extract_text() or ''
        ascii_raw_text = strip_accents(raw_text)
        has_first_half = FIRST_HALF_MARKER in ascii_raw_text
        has_second_half = SECOND_HALF_MARKER in ascii_raw_text
        if has_first_half or has_second_half:
            started = True
        elif started and TABLE_TWO_TITLE in ascii_raw_text:
            break
        else:
            continue
        page_text = _normalize_extracted_text(ascii_raw_text)
        if has_first_half:
            page_text = page_text.split('Descricao dos alimentos (%)', 1)[-1]
            for match in FIRST_HALF_RECORD_PATTERN.finditer(page_text):
                parsed = _parse_first_half_record(match.group('code'), match.group('description'), match.group('values'))
                if parsed:
                    entries.setdefault(parsed['code'], {}).update(parsed)
        if has_second_half:
            page_text = page_text.split('Alimento (mg)', 1)[-1]
            for match in SECOND_HALF_RECORD_PATTERN.finditer(page_text):
                parsed = _parse_second_half_record(match.group('code'), match.group('values'))
                if parsed and parsed['code'] in entries:
                    entries[parsed['code']].update(parsed)
    return entries



def _parse_first_half_record(code: str, description: str, values_blob: str) -> dict | None:
    description = description.strip(' |')
    values = values_blob.split()
    if len(values) != len(FIRST_HALF_FIELDS) or not description:
        return None
    parsed = {'code': code, 'description': description}
    for field, value in zip(FIRST_HALF_FIELDS, values, strict=True):
        parsed[field] = parse_nutrient_value(value)
    return parsed



def _parse_second_half_record(code: str, values_blob: str) -> dict | None:
    values = values_blob.split()
    if len(values) != len(SECOND_HALF_FIELDS):
        return None
    parsed = {'code': code}
    for field, value in zip(SECOND_HALF_FIELDS, values, strict=True):
        parsed[field] = parse_nutrient_value(value)
    return parsed


class TACOConnector:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.profile = get_source_profile(SourceType.taco)

    def search(self, query: str, *, page_size: int = 10, store_payload: bool = True) -> list[FoodIngestionPayload]:
        normalized_query = normalize_text(query)
        if not normalized_query:
            return []
        entries = _load_taco_entries(self.settings.taco_pdf_url)
        scored: list[tuple[float, dict]] = []
        query_tokens = set(normalized_query.split())
        for entry in entries.values():
            aliases = build_aliases(entry.get('description'))
            candidates = [normalize_text(entry.get('description'))] + [normalize_text(alias) for alias in aliases]
            candidate_scores = [fuzz.token_set_ratio(normalized_query, candidate) for candidate in candidates if candidate]
            if not candidate_scores:
                continue
            best_score = max(candidate_scores)
            token_overlap = max(len(query_tokens & set(candidate.split())) for candidate in candidates if candidate)
            if best_score >= 55 or token_overlap == len(query_tokens) or any(normalized_query in candidate for candidate in candidates):
                scored.append((best_score + (token_overlap * 10), entry))
        scored.sort(key=lambda item: item[0], reverse=True)
        foods: list[FoodIngestionPayload] = []
        for score, entry in scored[:page_size]:
            foods.append(self._build_payload(entry, score=score, store_payload=store_payload))
        return foods

    def _build_payload(self, entry: dict, *, score: float, store_payload: bool) -> FoodIngestionPayload:
        name = entry['description']
        food_kind = classify_food_kind(name)
        aliases = build_aliases(name)
        source_metadata = {
            'source_url': self.settings.taco_pdf_url,
            'search_score': round(score, 2),
            'license': 'Permite reproducao total ou parcial desde que citada a fonte.',
            'table_reference': 'Tabela 1 - composicao por 100 g de parte comestivel',
            'minerals': {
                key: str(entry.get(key)) if entry.get(key) is not None else None
                for key in ['magnesium', 'manganese', 'phosphorus', 'copper', 'zinc']
            },
        }
        return FoodIngestionPayload(
            external_id=entry['code'],
            source_id=entry['code'],
            source_type=SourceType.taco,
            source_name=self.profile.source_name,
            source_priority=self.profile.priority,
            confidence_score=self.profile.confidence_score,
            food_kind=food_kind,
            name=name,
            category_name='Tabela TACO',
            description='Tabela TACO por 100 g de parte comestivel.',
            serving_description='100 g de parte comestivel',
            serving_size=parse_nutrient_value('100'),
            serving_unit='g',
            calories=entry.get('calories'),
            protein=entry.get('protein'),
            carbs=entry.get('carbs'),
            fat=entry.get('fat'),
            fiber=entry.get('fiber'),
            sodium=entry.get('sodium'),
            cholesterol=entry.get('cholesterol'),
            calcium=entry.get('calcium'),
            iron=entry.get('iron'),
            potassium=entry.get('potassium'),
            is_generic=food_kind != FoodKind.industrialized,
            is_branded=False,
            language=self.profile.default_language,
            country=self.profile.default_country,
            aliases=aliases,
            source_metadata=source_metadata,
            raw_payload=entry if store_payload else None,
        )
