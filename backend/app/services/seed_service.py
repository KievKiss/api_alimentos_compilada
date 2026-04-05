from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Category, FoodKind, SourceType
from backend.app.normalizers.text import normalize_text
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.source_profiles import get_source_profile

BASE_CATEGORIES = [
    'Fruits',
    'Vegetables',
    'Dairy',
    'Grains',
    'Meat',
    'Beverages',
    'Snacks',
    'Supplements',
    'Legumes',
    'Prepared Foods',
    'Brazilian Staples',
]
MANUAL_PROFILE = get_source_profile(SourceType.manual)
BASE_FOODS = [
    FoodIngestionPayload(
        external_id='manual-oatmeal',
        source_id='manual-oatmeal',
        source_type=SourceType.manual,
        source_name=MANUAL_PROFILE.source_name,
        source_priority=MANUAL_PROFILE.priority,
        confidence_score=MANUAL_PROFILE.confidence_score,
        food_kind=FoodKind.generic,
        name='Oatmeal',
        category_name='Grains',
        serving_description='100 g',
        calories=Decimal('389.00'),
        protein=Decimal('16.90'),
        carbs=Decimal('66.30'),
        fat=Decimal('6.90'),
        fiber=Decimal('10.60'),
        serving_size=Decimal('100.00'),
        serving_unit='g',
        is_generic=True,
        aliases=['Rolled oats'],
        source_metadata={'seed': True},
    ),
    FoodIngestionPayload(
        external_id='manual-banana',
        source_id='manual-banana',
        source_type=SourceType.manual,
        source_name=MANUAL_PROFILE.source_name,
        source_priority=MANUAL_PROFILE.priority,
        confidence_score=MANUAL_PROFILE.confidence_score,
        food_kind=FoodKind.generic,
        name='Banana',
        category_name='Fruits',
        serving_description='100 g',
        calories=Decimal('89.00'),
        protein=Decimal('1.10'),
        carbs=Decimal('22.80'),
        fat=Decimal('0.30'),
        fiber=Decimal('2.60'),
        sugar=Decimal('12.20'),
        potassium=Decimal('358.00'),
        serving_size=Decimal('100.00'),
        serving_unit='g',
        is_generic=True,
        aliases=['Banana prata', 'Banana nanica'],
        source_metadata={'seed': True},
    ),
    FoodIngestionPayload(
        external_id='manual-arroz-branco-cozido',
        source_id='manual-arroz-branco-cozido',
        source_type=SourceType.manual,
        source_name=MANUAL_PROFILE.source_name,
        source_priority=MANUAL_PROFILE.priority,
        confidence_score=MANUAL_PROFILE.confidence_score,
        food_kind=FoodKind.culinary_preparation,
        name='Arroz branco cozido',
        category_name='Brazilian Staples',
        serving_description='100 g',
        calories=Decimal('128.00'),
        protein=Decimal('2.50'),
        carbs=Decimal('28.10'),
        fat=Decimal('0.20'),
        fiber=Decimal('1.60'),
        serving_size=Decimal('100.00'),
        serving_unit='g',
        is_generic=True,
        aliases=['Arroz cozido'],
        source_metadata={'seed': True},
    ),
    FoodIngestionPayload(
        external_id='manual-feijao-carioca-cozido',
        source_id='manual-feijao-carioca-cozido',
        source_type=SourceType.manual,
        source_name=MANUAL_PROFILE.source_name,
        source_priority=MANUAL_PROFILE.priority,
        confidence_score=MANUAL_PROFILE.confidence_score,
        food_kind=FoodKind.culinary_preparation,
        name='Feijao carioca cozido',
        category_name='Brazilian Staples',
        serving_description='100 g',
        calories=Decimal('76.00'),
        protein=Decimal('4.80'),
        carbs=Decimal('13.60'),
        fat=Decimal('0.50'),
        fiber=Decimal('8.50'),
        serving_size=Decimal('100.00'),
        serving_unit='g',
        is_generic=True,
        aliases=['Feijao carioca cozido'],
        source_metadata={'seed': True},
    ),
]


class SeedService:
    def __init__(self, db: Session):
        self.db = db
        self.ingestion_service = IngestionService(db)

    def seed(self) -> None:
        for category_name in BASE_CATEGORIES:
            normalized = normalize_text(category_name)
            category = self.db.scalar(select(Category).where(Category.normalized_name == normalized, Category.parent_id.is_(None)))
            if not category:
                self.db.add(Category(name=category_name, normalized_name=normalized))
        self.db.commit()
        for food in BASE_FOODS:
            self.ingestion_service.upsert_food(food)
