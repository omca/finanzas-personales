from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import PK, Auditoria, Base, BigId, Dinero


class PeriodoFacturacion(Auditoria, Base):
    __tablename__ = "periodo_facturacion"
    __table_args__ = (
        UniqueConstraint("tarjeta_id", "fecha_cierre"),
        CheckConstraint("estado IN ('ABIERTO','CONCILIADO')", name="estado"),
        CheckConstraint("fecha_inicio <= fecha_cierre", name="rango"),
    )

    id: Mapped[PK]
    tarjeta_id: Mapped[int] = mapped_column(BigId, ForeignKey("tarjeta.id"))
    fecha_inicio: Mapped[date]
    fecha_cierre: Mapped[date]
    estado: Mapped[str] = mapped_column(String(10), server_default="ABIERTO")
    total_facturado_pen: Mapped[Decimal | None] = mapped_column(Dinero)
    total_facturado_usd: Mapped[Decimal | None] = mapped_column(Dinero)
    saldo_anterior_pen: Mapped[Decimal | None] = mapped_column(Dinero)
    saldo_anterior_usd: Mapped[Decimal | None] = mapped_column(Dinero)
    pago_minimo_pen: Mapped[Decimal | None] = mapped_column(Dinero)
    pago_minimo_usd: Mapped[Decimal | None] = mapped_column(Dinero)
