"""semillas: categorías

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (nombre, color, excluir_de_gasto)
CATEGORIAS = [
    ("Servicios del hogar", "#F59E0B", False),
    ("Transporte", "#3B82F6", False),
    ("Salud", "#EF4444", False),
    ("Restaurantes/Ocio", "#EC4899", False),
    ("Supermercado/Tiendas", "#10B981", False),
    ("Suscripciones/Educación", "#8B5CF6", False),
    ("Seguros", "#0EA5E9", False),
    ("Deuda y cargos bancarios", "#64748B", False),
    ("Otros", "#9CA3AF", False),
    ("Pagos a la tarjeta", "#22C55E", True),
]


def upgrade() -> None:
    conn = op.get_bind()
    for nombre, color, excluir in CATEGORIAS:
        conn.execute(
            sa.text(
                "INSERT IGNORE INTO categoria (nombre, color, excluir_de_gasto) VALUES (:n, :c, :e)"
            ),
            {"n": nombre, "c": color, "e": excluir},
        )


def downgrade() -> None:
    op.execute(
        "DELETE FROM categoria "
        "WHERE id NOT IN (SELECT categoria_id FROM movimiento WHERE categoria_id IS NOT NULL)"
    )
