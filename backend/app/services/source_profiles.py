from dataclasses import dataclass
from decimal import Decimal

from backend.app.models import SourceType


@dataclass(frozen=True)
class SourceProfile:
    source_name: str
    priority: int
    confidence_score: Decimal
    default_language: str
    default_country: str | None = None


SOURCE_PROFILES: dict[SourceType, SourceProfile] = {
    SourceType.manual: SourceProfile('MANUAL', 120, Decimal('1.0000'), 'pt-BR', 'BR'),
    SourceType.tbca: SourceProfile('TBCA', 110, Decimal('0.9800'), 'pt-BR', 'BR'),
    SourceType.taco: SourceProfile('TACO', 100, Decimal('0.9500'), 'pt-BR', 'BR'),
    SourceType.open_food_facts: SourceProfile('OPEN_FOOD_FACTS', 80, Decimal('0.8200'), 'pt-BR', None),
    SourceType.usda: SourceProfile('USDA', 60, Decimal('0.7400'), 'en-US', 'US'),
}


def get_source_profile(source_type: SourceType) -> SourceProfile:
    return SOURCE_PROFILES[source_type]
