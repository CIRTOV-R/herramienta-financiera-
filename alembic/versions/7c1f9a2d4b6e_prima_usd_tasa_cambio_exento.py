"""prima USD, tasa de cambio y monto exento

Revision ID: 7c1f9a2d4b6e
Revises: 3b5e55ad3f06
Create Date: 2026-11-05

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c1f9a2d4b6e'
down_revision: Union[str, None] = '3b5e55ad3f06'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'ventas',
        sa.Column('prima_total_usd', sa.DECIMAL(precision=15, scale=2), nullable=True),
    )
    op.add_column(
        'ventas',
        sa.Column(
            'moneda',
            sa.String(length=3),
            nullable=False,
            server_default='BS',
        ),
    )
    op.add_column(
        'ventas',
        sa.Column('tasa_cambio', sa.DECIMAL(precision=15, scale=4), nullable=True),
    )
    op.add_column(
        'facturas',
        sa.Column('exento', sa.DECIMAL(precision=15, scale=2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('facturas', 'exento')
    op.drop_column('ventas', 'tasa_cambio')
    op.drop_column('ventas', 'moneda')
    op.drop_column('ventas', 'prima_total_usd')
