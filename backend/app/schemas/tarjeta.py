from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import Field

from app.schemas.comunes import Entrada, Salida, Texto

Ultimos4 = Annotated[str, Field(pattern=r"^[0-9]{4}$", examples=["0000"])]
DiaCierre = Annotated[int, Field(ge=1, le=31)]


class TarjetaCrear(Entrada):
    alias: Texto(50)
    banco: Texto(50)
    ultimos_4: Ultimos4
    dia_cierre: DiaCierre


class TarjetaOut(Salida):
    id: int
    alias: str
    banco: str
    ultimos_4: str
    dia_cierre: int


class PeriodoOut(Salida):
    id: int
    fecha_inicio: date
    fecha_cierre: date
    estado: str
    total_facturado_pen: Decimal | None
    total_facturado_usd: Decimal | None
    saldo_anterior_pen: Decimal | None
    saldo_anterior_usd: Decimal | None
    pago_minimo_pen: Decimal | None
    pago_minimo_usd: Decimal | None
