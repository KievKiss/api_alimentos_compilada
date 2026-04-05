from decimal import Decimal

from backend.app.db.session import SessionLocal
from backend.app.models import SourceType
from backend.app.schemas.ingestion import FoodIngestionPayload
from backend.app.services.ingestion_service import IngestionService
from backend.app.repositories.food_repository import FoodRepository



def test_deduplication_preserves_higher_priority_brazilian_source():
    db = SessionLocal()
    try:
        service = IngestionService(db)
        tbca_payload = FoodIngestionPayload(
            external_id='tbca-feijao-carioca-cozido',
            source_id='tbca-feijao-carioca-cozido',
            source_type=SourceType.tbca,
            source_name='TBCA',
            source_priority=110,
            confidence_score=Decimal('0.9800'),
            name='Feijao carioca cozido',
            category_name='Leguminosas',
            serving_description='100 g',
            serving_size=Decimal('100.00'),
            serving_unit='g',
            calories=Decimal('76.00'),
            protein=Decimal('4.80'),
            carbs=Decimal('13.60'),
            fiber=Decimal('8.50'),
            is_generic=True,
        )
        usda_payload = FoodIngestionPayload(
            external_id='usda-carioca-beans-cooked',
            source_id='usda-carioca-beans-cooked',
            source_type=SourceType.usda,
            source_name='USDA',
            source_priority=60,
            confidence_score=Decimal('0.7400'),
            name='Feijao carioca cozido',
            category_name='Leguminosas',
            serving_description='100 g',
            serving_size=Decimal('100.00'),
            serving_unit='g',
            calories=Decimal('80.00'),
            protein=Decimal('4.00'),
            carbs=Decimal('14.00'),
            is_generic=True,
        )

        food, action = service.upsert_food(tbca_payload)
        assert action == 'created'
        merged, action = service.upsert_food(usda_payload)
        assert action == 'updated'
        assert merged.id == food.id
        assert merged.source_type == SourceType.tbca
        assert merged.source_name == 'TBCA'
        assert merged.source_priority == 110
        assert len(merged.sources) == 2
        assert {source.source_type for source in merged.sources} == {SourceType.tbca, SourceType.usda}
    finally:
        db.close()



def test_short_portuguese_query_does_not_confuse_maca_with_macaxeira():
    db = SessionLocal()
    try:
        service = IngestionService(db)
        repository = FoodRepository(db)
        service.upsert_food(
            FoodIngestionPayload(
                external_id='tbca-mandioca-brasil',
                source_id='tbca-mandioca-brasil',
                source_type=SourceType.tbca,
                source_name='TBCA',
                source_priority=110,
                confidence_score=Decimal('0.9800'),
                name='Mandioca (aipim, macaxeira), cozida',
                category_name='Tuberculos',
                serving_description='100 g',
                serving_size=Decimal('100.00'),
                serving_unit='g',
                calories=Decimal('120.00'),
                carbs=Decimal('29.80'),
                is_generic=True,
                aliases=['Macaxeira cozida', 'Aipim cozido'],
            )
        )

        foods, total = repository.search('maca', page=1, limit=10)

        assert total == 0
        assert foods == []
    finally:
        db.close()
