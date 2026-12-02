from sqlalchemy import CHAR, CheckConstraint, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import PK, Auditoria, Base


class Tarjeta(Auditoria, Base):
    __tablename__ = "tarjeta"
    __table_args__ = (
        CheckConstraint("dia_cierre BETWEEN 1 AND 31", name="dia_cierre"),
        CheckConstraint("ultimos_4 REGEXP '^[0-9]{4}$'", name="ultimos_4"),
    )

    id: Mapped[PK]
    alias: Mapped[str] = mapped_column(String(50), unique=True)
    banco: Mapped[str] = mapped_column(String(50))
    ultimos_4: Mapped[str] = mapped_column(CHAR(4))
    dia_cierre: Mapped[int] = mapped_column(SmallInteger)
