from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, model_validator

from app.models.enums import Moneda, OrigenMovimiento, TipoMovimiento
from app.schemas.comunes import Entrada, Monto, Salida, Texto

ZONA = ZoneInfo("America/Lima")


def _no_futura(v: date) -> date:
    if v > datetime.now(ZONA).date():
        raise ValueError("la fecha no puede ser futura")
    return v


FechaConsumo = Annotated[date, AfterValidator(_no_futura)]


class MovimientoCrear(Entrada):
    tarjeta_id: int
    fecha_consumo: FechaConsumo
    fecha_proceso: date | None = None
    descripcion: Texto(255)
    monto: Monto
    moneda: Moneda
    tipo: TipoMovimiento
    categoria_id: int | None = None
    origen: OrigenMovimiento

    @model_validator(mode="after")
    def _orden_fechas(self):
        if self.fecha_proceso and self.fecha_proceso < self.fecha_consumo:
            raise ValueError("fecha_proceso no puede ser anterior a fecha_consumo")
        return self


class PeriodoResumen(Salida):
    id: int
    tarjeta_id: int
    fecha_inicio: date
    fecha_cierre: date


class CategoriaResumen(Salida):
    id: int
    nombre: str
    color: str


class MovimientoOut(Salida):
    id: int
    fecha_consumo: date
    fecha_proceso: date
    fecha_proceso_estimada: bool
    descripcion: str
    monto: Decimal
    moneda: Moneda
    tipo: TipoMovimiento
    origen: OrigenMovimiento
    periodo: PeriodoResumen
    categoria: CategoriaResumen | None
