"""Create iaq_fact table for ODS long format storage

Revision ID: create_iaq_fact_table
Revises: 
Create Date: 2025-07-13 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'create_iaq_fact_table'
down_revision = '1a31ce608336'
branch_labels = None
depends_on = None


def upgrade():
    # Create iaq_fact table for ODS long format storage
    op.create_table('iaq_fact',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('ts', postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('building', sa.Text(), nullable=True),
        sa.Column('space', sa.Text(), nullable=True),
        sa.Column('level', sa.Text(), nullable=True),
        sa.Column('metric', sa.Text(), nullable=True),
        sa.Column('value', sa.Numeric(), nullable=True),
        sa.Column('kafka_offset', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ts', 'space', 'metric', name='uq_iaq_fact_ts_space_metric')
    )
    
    # Create indexes for performance
    op.create_index('ix_iaq_fact_ts', 'iaq_fact', ['ts'])
    op.create_index('ix_iaq_fact_space', 'iaq_fact', ['space'])
    op.create_index('ix_iaq_fact_metric', 'iaq_fact', ['metric'])
    op.create_index('ix_iaq_fact_ts_space_metric', 'iaq_fact', ['ts', 'space', 'metric'])


def downgrade():
    op.drop_index('ix_iaq_fact_ts_space_metric', table_name='iaq_fact')
    op.drop_index('ix_iaq_fact_metric', table_name='iaq_fact')
    op.drop_index('ix_iaq_fact_space', table_name='iaq_fact')
    op.drop_index('ix_iaq_fact_ts', table_name='iaq_fact')
    op.drop_table('iaq_fact')