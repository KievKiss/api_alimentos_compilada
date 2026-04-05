from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Category, SourceType
from backend.app.normalizers.text import normalize_text
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.ingestion_service import IngestionService

BASE_CATEGORIES = ['Fruits', 'Vegetables', 'Dairy', 'Grains', 'Meat', 'Beverages', 'Snacks', 'Supplements', 'Legumes', 'Prepared Foods']
BASE_FOODS = [
    FoodIngestionPayload(external_id='manual-oatmeal', source_id='manual-oatmeal', source_type=SourceType.manual, name='Oatmeal', category_name='Grains', calories=Decimal('389.00'), protein=Decimal('16.90'), carbs=Decimal('66.30'), fat=Decimal('6.90'), fiber=Decimal('10.60'), serving_size=Decimal('100.00'), serving_unit='g', is_generic=True, aliases=['Rolled oats']),
    FoodIngestionPayload(external_id='manual-banana', source_id='manual-banana', source_type=SourceType.manual, name='Banana', category_name='Fruits', calories=Decimal('89.00'), protein=Decimal('1.10'), carbs=Decimal('22.80'), fat=Decimal('0.30'), fiber=Decimal('2.60'), sugar=Decimal('12.20'), potassium=Decimal('358.00'), serving_size=Decimal('100.00'), serving_unit='g', is_generic=True, aliases=['Banana prata', 'Banana nanica']),
    FoodIngestionPayload(external_id='manual-greek-yogurt', source_id='manual-greek-yogurt', source_type=SourceType.manual, name='Greek Yogurt Plain', brand_name='House Brand', category_name='Dairy', calories=Decimal('59.00'), protein=Decimal('10.00'), carbs=Decimal('3.60'), fat=Decimal('0.40'), serving_size=Decimal('100.00'), serving_unit='g', is_generic=False, is_branded=True, aliases=['Iogurte grego natural']),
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
