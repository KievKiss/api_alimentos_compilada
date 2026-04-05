"""add request payload to import jobs"""

from alembic import op
import sqlalchemy as sa


revision = '0002_import_jobs_request_payload'
down_revision = '0001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('import_jobs', sa.Column('request_payload', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('import_jobs', 'request_payload')
