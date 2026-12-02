from datetime import date
from decimal import Decimal

from app.models.enums import Moneda
from app.schemas.comunes import Entrada, Monto, Salida


class IngresoCrear(Entrada):
    monto_neto: Monto
    moneda: Moneda = Moneda.PEN
    vigente_desde: date


class IngresoOut(Salida):
    id: int
    monto_neto: Decimal
    moneda: Moneda
    vigente_desde: date
    vigente_hasta: date | None
