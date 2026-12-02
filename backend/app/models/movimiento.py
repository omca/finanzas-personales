from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import PK, Auditoria, Base, BigId, Dinero
from app.db.base import Moneda as MonedaCol
from app.models.categoria import Categoria
from app.models.enums import OrigenMovimiento, TipoMovimiento
from app.models.periodo import PeriodoFacturacion


def _en(valores) -> str:
    return ", ".join(f"'{v.value}'" for v in valores)


class Movimiento(Auditoria, Base):
    __tablename__ = "movimiento"
    __table_args__ = (
        CheckConstraint("monto > 0", name="monto"),
        CheckConstraint("moneda IN ('PEN','USD')", name="moneda"),
        CheckConstraint(f"tipo IN ({_en(TipoMovimiento)})", name="tipo"),
        CheckConstraint(f"origen IN ({_en(OrigenMovimiento)})", name="origen"),
        CheckConstraint("fecha_proceso >= fecha_consumo", name="fechas"),
    )

    id: Mapped[PK]
    periodo_id: Mapped[int] = mapped_column(BigId, ForeignKey("periodo_facturacion.id"), index=True)
    fecha_consumo: Mapped[date] = mapped_column(index=True)
    fecha_proceso: Mapped[date]
    fecha_proceso_estimada: Mapped[bool] = mapped_column(Boolean)
    descripcion: Mapped[str] = mapped_column(String(255))
    monto: Mapped[Decimal] = mapped_column(Dinero)
    moneda: Mapped[str] = mapped_column(MonedaCol)
    tipo: Mapped[str] = mapped_column(String(15))
    categoria_id: Mapped[int | None] = mapped_column(BigId, ForeignKey("categoria.id"), index=True)
    origen: Mapped[str] = mapped_column(String(15))

    periodo: Mapped[PeriodoFacturacion] = relationship(lazy="joined")
    categoria: Mapped[Categoria | None] = relationship(lazy="joined")
