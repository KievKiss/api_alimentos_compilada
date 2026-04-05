"""initial schema"""

from alembic import op
import sqlalchemy as sa


revision = '0001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None

source_type_enum = sa.Enum('manual', 'open_food_facts', 'usda', name='sourcetype', native_enum=False)
import_status_enum = sa.Enum('pending', 'running', 'completed', 'failed', name='importjobstatus', native_enum=False)
barcode_type_enum = sa.Enum('EAN8', 'UPC', 'EAN13', 'GTIN14', 'UNKNOWN', name='barcodetype', native_enum=False)


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS pg_trgm')
    op.execute('CREATE EXTENSION IF NOT EXISTS unaccent')

    op.create_table(
        'admin_users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(length=100), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        'brands',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('normalized_name', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('normalized_name', name='uq_brands_normalized_name'),
    )
    op.create_index('ix_brands_normalized_name', 'brands', ['normalized_name'])

    op.create_table(
        'categories',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('normalized_name', sa.String(length=255), nullable=False),
        sa.Column('parent_id', sa.Integer(), sa.ForeignKey('categories.id', ondelete='SET NULL')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('normalized_name', 'parent_id', name='uq_categories_normalized_parent'),
    )
    op.create_index('ix_categories_normalized_name', 'categories', ['normalized_name'])

    op.create_table(
        'foods',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('external_id', sa.String(length=100)),
        sa.Column('source_id', sa.String(length=100)),
        sa.Column('source_type', source_type_enum, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('normalized_name', sa.String(length=255), nullable=False),
        sa.Column('brand_id', sa.Integer(), sa.ForeignKey('brands.id', ondelete='SET NULL')),
        sa.Column('category_id', sa.Integer(), sa.ForeignKey('categories.id', ondelete='SET NULL')),
        sa.Column('subcategory', sa.String(length=255)),
        sa.Column('description', sa.Text()),
        sa.Column('serving_size', sa.Numeric(10, 2)),
        sa.Column('serving_unit', sa.String(length=50)),
        sa.Column('calories', sa.Numeric(10, 2)),
        sa.Column('protein', sa.Numeric(10, 2)),
        sa.Column('carbs', sa.Numeric(10, 2)),
        sa.Column('fat', sa.Numeric(10, 2)),
        sa.Column('fiber', sa.Numeric(10, 2)),
        sa.Column('sugar', sa.Numeric(10, 2)),
        sa.Column('sodium', sa.Numeric(10, 2)),
        sa.Column('saturated_fat', sa.Numeric(10, 2)),
        sa.Column('trans_fat', sa.Numeric(10, 2)),
        sa.Column('cholesterol', sa.Numeric(10, 2)),
        sa.Column('calcium', sa.Numeric(10, 2)),
        sa.Column('iron', sa.Numeric(10, 2)),
        sa.Column('potassium', sa.Numeric(10, 2)),
        sa.Column('is_generic', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('is_branded', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('language', sa.String(length=20), nullable=False, server_default='pt-BR'),
        sa.Column('country', sa.String(length=10)),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_foods_external_id', 'foods', ['external_id'])
    op.create_index('ix_foods_source_type', 'foods', ['source_type'])
    op.create_index('ix_foods_normalized_name', 'foods', ['normalized_name'])
    op.execute('CREATE INDEX ix_foods_normalized_name_trgm ON foods USING gin (normalized_name gin_trgm_ops)')

    op.create_table(
        'food_barcodes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('food_id', sa.Integer(), sa.ForeignKey('foods.id', ondelete='CASCADE'), nullable=False),
        sa.Column('barcode', sa.String(length=32), nullable=False),
        sa.Column('barcode_type', barcode_type_enum, nullable=False),
        sa.Column('source_type', source_type_enum, nullable=False),
        sa.Column('source_id', sa.String(length=100)),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('barcode', name='uq_food_barcodes_barcode'),
    )
    op.create_index('ix_food_barcodes_barcode', 'food_barcodes', ['barcode'])

    op.create_table(
        'food_aliases',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('food_id', sa.Integer(), sa.ForeignKey('foods.id', ondelete='CASCADE'), nullable=False),
        sa.Column('alias', sa.String(length=255), nullable=False),
        sa.Column('normalized_alias', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('food_id', 'normalized_alias', name='uq_food_aliases_food_alias'),
    )
    op.create_index('ix_food_aliases_normalized_alias', 'food_aliases', ['normalized_alias'])
    op.execute('CREATE INDEX ix_food_aliases_normalized_alias_trgm ON food_aliases USING gin (normalized_alias gin_trgm_ops)')

    op.create_table(
        'food_sources',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('food_id', sa.Integer(), sa.ForeignKey('foods.id', ondelete='CASCADE'), nullable=False),
        sa.Column('source_type', source_type_enum, nullable=False),
        sa.Column('external_id', sa.String(length=100), nullable=False),
        sa.Column('raw_payload', sa.JSON()),
        sa.Column('imported_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('source_type', 'external_id', name='uq_food_sources_source_external'),
    )

    op.create_table(
        'import_jobs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source_type', source_type_enum, nullable=False),
        sa.Column('status', import_status_enum, nullable=False),
        sa.Column('total_processed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_created', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_updated', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_skipped', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_failed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('finished_at', sa.DateTime(timezone=True)),
        sa.Column('logs', sa.Text()),
    )
    op.create_index('ix_import_jobs_source_type', 'import_jobs', ['source_type'])


def downgrade() -> None:
    op.drop_index('ix_import_jobs_source_type', table_name='import_jobs')
    op.drop_table('import_jobs')
    op.drop_table('food_sources')
    op.execute('DROP INDEX IF EXISTS ix_food_aliases_normalized_alias_trgm')
    op.drop_index('ix_food_aliases_normalized_alias', table_name='food_aliases')
    op.drop_table('food_aliases')
    op.drop_index('ix_food_barcodes_barcode', table_name='food_barcodes')
    op.drop_table('food_barcodes')
    op.execute('DROP INDEX IF EXISTS ix_foods_normalized_name_trgm')
    op.drop_index('ix_foods_normalized_name', table_name='foods')
    op.drop_index('ix_foods_source_type', table_name='foods')
    op.drop_index('ix_foods_external_id', table_name='foods')
    op.drop_table('foods')
    op.drop_index('ix_categories_normalized_name', table_name='categories')
    op.drop_table('categories')
    op.drop_index('ix_brands_normalized_name', table_name='brands')
    op.drop_table('brands')
    op.drop_table('admin_users')
