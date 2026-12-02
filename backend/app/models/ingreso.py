from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import PK, Auditoria, Base, Dinero
from app.db.base import Moneda as MonedaCol


class Ingreso(Auditoria, Base):
    __tablename__ = "ingreso"
    __table_args__ = (
        CheckConstraint("monto_neto > 0", name="monto_neto"),
        CheckConstraint("moneda IN ('PEN','USD')", name="moneda"),
        CheckConstraint("vigente_hasta IS NULL OR vigente_hasta >= vigente_desde", name="vigencia"),
    )

    id: Mapped[PK]
    monto_neto: Mapped[Decimal] = mapped_column(Dinero)
    moneda: Mapped[str] = mapped_column(MonedaCol)
    vigente_desde: Mapped[date]
    vigente_hasta: Mapped[date | None]
