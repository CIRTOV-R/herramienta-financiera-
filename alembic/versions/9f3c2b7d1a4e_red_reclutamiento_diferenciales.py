"""red de reclutamiento y comisiones diferenciales

Revision ID: 9f3c2b7d1a4e
Revises: 7c1f9a2d4b6e
Create Date: 2026-11-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9f3c2b7d1a4e"
down_revision: Union[str, None] = "7c1f9a2d4b6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "vendedores",
        sa.Column("asesor_superior_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_vendedores_asesor_superior_id",
        "vendedores",
        "vendedores",
        ["asesor_superior_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "idx_vendedores_asesor_superior_id",
        "vendedores",
        ["asesor_superior_id"],
    )

    op.create_table(
        "comisiones_diferenciales",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("venta_id", sa.Integer(), nullable=False),
        sa.Column("asesor_id", sa.Integer(), nullable=False),
        sa.Column("asesor_inferior_id", sa.Integer(), nullable=True),
        sa.Column("nivel_asesor", sa.String(length=20), nullable=False),
        sa.Column("nivel_inferior", sa.String(length=20), nullable=False),
        sa.Column(
            "porcentaje_nivel", sa.DECIMAL(precision=5, scale=2), nullable=False
        ),
        sa.Column(
            "porcentaje_inferior", sa.DECIMAL(precision=5, scale=2), nullable=False
        ),
        sa.Column(
            "porcentaje_diferencial",
            sa.DECIMAL(precision=7, scale=4),
            nullable=False,
        ),
        sa.Column("monto", sa.DECIMAL(precision=15, scale=2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "monto > 0", name="check_diferencial_monto_positivo"
        ),
        sa.CheckConstraint(
            "porcentaje_diferencial > 0",
            name="check_diferencial_porcentaje_positivo",
        ),
        sa.ForeignKeyConstraint(
            ["asesor_id"], ["vendedores.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["asesor_inferior_id"], ["vendedores.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["venta_id"], ["ventas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "venta_id",
            "asesor_id",
            name="uq_comisiones_diferenciales_venta_asesor",
        ),
    )
    op.create_index(
        "idx_comisiones_diferenciales_venta_id",
        "comisiones_diferenciales",
        ["venta_id"],
    )
    op.create_index(
        "idx_comisiones_diferenciales_asesor_id",
        "comisiones_diferenciales",
        ["asesor_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_comisiones_diferenciales_asesor_id",
        table_name="comisiones_diferenciales",
    )
    op.drop_index(
        "idx_comisiones_diferenciales_venta_id",
        table_name="comisiones_diferenciales",
    )
    op.drop_table("comisiones_diferenciales")
    op.drop_index(
        "idx_vendedores_asesor_superior_id", table_name="vendedores"
    )
    op.drop_constraint(
        "fk_vendedores_asesor_superior_id", "vendedores", type_="foreignkey"
    )
    op.drop_column("vendedores", "asesor_superior_id")
