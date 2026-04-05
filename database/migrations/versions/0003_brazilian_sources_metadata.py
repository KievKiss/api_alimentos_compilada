"""brazilian sources and source priority metadata"""

from alembic import op
import sqlalchemy as sa


revision = '0003_brazilian_sources_metadata'
down_revision = '0002_import_jobs_request_payload'
branch_labels = None
depends_on = None

food_kind_enum = sa.Enum('generic', 'culinary_preparation', 'industrialized', 'manual', name='foodkind', native_enum=False)


def upgrade() -> None:
    op.add_column('foods', sa.Column('source_name', sa.String(length=100), nullable=True))
    op.add_column('foods', sa.Column('source_priority', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('foods', sa.Column('confidence_score', sa.Numeric(5, 4), nullable=True))
    op.add_column('foods', sa.Column('food_kind', food_kind_enum, nullable=False, server_default='generic'))
    op.add_column('foods', sa.Column('serving_description', sa.String(length=255), nullable=True))
    op.create_index('ix_foods_source_priority', 'foods', ['source_priority'])
    op.create_index('ix_foods_food_kind', 'foods', ['food_kind'])

    op.add_column('food_sources', sa.Column('source_name', sa.String(length=100), nullable=True))
    op.add_column('food_sources', sa.Column('source_priority', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('food_sources', sa.Column('confidence_score', sa.Numeric(5, 4), nullable=True))
    op.add_column('food_sources', sa.Column('source_metadata', sa.JSON(), nullable=True))

    op.execute(
        """
        UPDATE foods
        SET
            source_name = CASE source_type
                WHEN 'manual' THEN 'MANUAL'
                WHEN 'tbca' THEN 'TBCA'
                WHEN 'taco' THEN 'TACO'
                WHEN 'open_food_facts' THEN 'OPEN_FOOD_FACTS'
                WHEN 'usda' THEN 'USDA'
                ELSE UPPER(source_type)
            END,
            source_priority = CASE source_type
                WHEN 'manual' THEN 120
                WHEN 'tbca' THEN 110
                WHEN 'taco' THEN 100
                WHEN 'open_food_facts' THEN 80
                WHEN 'usda' THEN 60
                ELSE 0
            END,
            confidence_score = CASE source_type
                WHEN 'manual' THEN 1.0000
                WHEN 'tbca' THEN 0.9800
                WHEN 'taco' THEN 0.9500
                WHEN 'open_food_facts' THEN 0.8200
                WHEN 'usda' THEN 0.7400
                ELSE NULL
            END,
            food_kind = CASE
                WHEN source_type = 'manual' THEN 'manual'
                WHEN is_branded IS TRUE THEN 'industrialized'
                ELSE 'generic'
            END
        """
    )
    op.execute(
        """
        UPDATE food_sources
        SET
            source_name = CASE source_type
                WHEN 'manual' THEN 'MANUAL'
                WHEN 'tbca' THEN 'TBCA'
                WHEN 'taco' THEN 'TACO'
                WHEN 'open_food_facts' THEN 'OPEN_FOOD_FACTS'
                WHEN 'usda' THEN 'USDA'
                ELSE UPPER(source_type)
            END,
            source_priority = CASE source_type
                WHEN 'manual' THEN 120
                WHEN 'tbca' THEN 110
                WHEN 'taco' THEN 100
                WHEN 'open_food_facts' THEN 80
                WHEN 'usda' THEN 60
                ELSE 0
            END,
            confidence_score = CASE source_type
                WHEN 'manual' THEN 1.0000
                WHEN 'tbca' THEN 0.9800
                WHEN 'taco' THEN 0.9500
                WHEN 'open_food_facts' THEN 0.8200
                WHEN 'usda' THEN 0.7400
                ELSE NULL
            END
        """
    )

    op.alter_column('foods', 'source_name', nullable=False)
    op.alter_column('food_sources', 'source_name', nullable=False)
    op.alter_column('foods', 'source_priority', server_default=None)
    op.alter_column('foods', 'food_kind', server_default=None)
    op.alter_column('food_sources', 'source_priority', server_default=None)


def downgrade() -> None:
    op.drop_column('food_sources', 'source_metadata')
    op.drop_column('food_sources', 'confidence_score')
    op.drop_column('food_sources', 'source_priority')
    op.drop_column('food_sources', 'source_name')

    op.drop_index('ix_foods_food_kind', table_name='foods')
    op.drop_index('ix_foods_source_priority', table_name='foods')
    op.drop_column('foods', 'serving_description')
    op.drop_column('foods', 'food_kind')
    op.drop_column('foods', 'confidence_score')
    op.drop_column('foods', 'source_priority')
    op.drop_column('foods', 'source_name')
