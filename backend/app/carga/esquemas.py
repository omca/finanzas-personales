"""Formato de los archivos de privado/cargas/ (spec 002)."""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, TypeAdapter, model_validator

from app.models.enums import Moneda, TipoMovimiento
from app.schemas.comunes import Entrada, Monto, Texto
from app.schemas.ingreso import IngresoCrear
from app.schemas.movimiento import FechaConsumo
from app.schemas.tarjeta import TarjetaCrear

Saldo = Annotated[Decimal, Field(max_digits=12, decimal_places=2)]


class Fila(Entrada):
    fecha_consumo: FechaConsumo
    descripcion: Texto(255)
    monto: Monto
    moneda: Moneda
    tipo: TipoMovimiento
    categoria: str | None = None


class FilaOficial(Fila):
    fecha_proceso: date

    @model_validator(mode="after")
    def _orden(self):
        if self.fecha_proceso < self.fecha_consumo:
            raise ValueError("fecha_proceso no puede ser anterior a fecha_consumo")
        return self


class Totales(Entrada):
    saldo_anterior: Saldo
    total_facturado: Saldo
    pago_minimo: Annotated[Saldo, Field(ge=0)]


class Accion(StrEnum):
    MOVER = "MOVER"
    ELIMINAR = "ELIMINAR"


class Sobrante(Entrada):
    fecha_consumo: date
    descripcion: Texto(255)
    monto: Monto
    moneda: Moneda
    accion: Accion


class TotalesPorMoneda(Entrada):
    PEN: Totales
    USD: Totales


class Configuracion(Entrada):
    clase: Literal["CONFIGURACION"]
    tarjeta: TarjetaCrear
    ingreso: IngresoCrear


class Captura(Entrada):
    clase: Literal["CAPTURA_APP"]
    tarjeta: str
    movimientos: Annotated[list[Fila], Field(min_length=1)]


class EstadoCuenta(Entrada):
    clase: Literal["ESTADO_CUENTA"]
    tarjeta: str
    fecha_cierre: date
    totales: TotalesPorMoneda
    movimientos: Annotated[list[FilaOficial], Field(min_length=1)]
    sobrantes: list[Sobrante] = []


Archivo = TypeAdapter(
    Annotated[Configuracion | Captura | EstadoCuenta, Field(discriminator="clase")]
)
