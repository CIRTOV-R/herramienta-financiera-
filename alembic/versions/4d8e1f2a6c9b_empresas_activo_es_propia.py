"""empresas activo y firma propia

Revision ID: 4d8e1f2a6c9b
Revises: 9f3c2b7d1a4e
Create Date: 2026-11-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4d8e1f2a6c9b"
down_revision: Union[str, None] = "9f3c2b7d1a4e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "empresas",
        sa.Column(
            "es_propia",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "empresas",
        sa.Column(
            "activo",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.create_index("idx_empresas_activo", "empresas", ["activo"])


def downgrade() -> None:
    op.drop_index("idx_empresas_activo", table_name="empresas")
    op.drop_column("empresas", "activo")
    op.drop_column("empresas", "es_propia")
