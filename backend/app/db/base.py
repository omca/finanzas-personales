from datetime import datetime
from typing import Annotated

from sqlalchemy import CHAR, MetaData, Numeric, text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Nombres deterministas para que Alembic pueda borrar/alterar constraints.
CONVENCION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}

BigId = BIGINT(unsigned=True)
Dinero = Numeric(12, 2)
Moneda = CHAR(3)

PK = Annotated[int, mapped_column(BigId, primary_key=True, autoincrement=True)]


class Base(DeclarativeBase):
    """Base de todos los modelos SQLAlchemy (Alembic usa su metadata)."""

    metadata = MetaData(naming_convention=CONVENCION)


class Auditoria:
    """Marcas de tiempo en UTC, mantenidas por MySQL."""

    creado_en: Mapped[datetime] = mapped_column(
        DATETIME(fsp=6), server_default=text("CURRENT_TIMESTAMP(6)")
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DATETIME(fsp=6),
        server_default=text("CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)"),
    )
