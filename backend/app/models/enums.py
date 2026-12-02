from enum import StrEnum


class Moneda(StrEnum):
    PEN = "PEN"
    USD = "USD"


class TipoMovimiento(StrEnum):
    CONSUMO = "CONSUMO"
    PAGO_SERVICIO = "PAGO_SERVICIO"
    CARGO = "CARGO"
    COMISION = "COMISION"
    INTERES = "INTERES"
    SEGURO = "SEGURO"
    PAGO = "PAGO"
    DEVOLUCION = "DEVOLUCION"


class OrigenMovimiento(StrEnum):
    CAPTURA_APP = "CAPTURA_APP"
    ESTADO_CUENTA = "ESTADO_CUENTA"


class EstadoPeriodo(StrEnum):
    ABIERTO = "ABIERTO"
    CONCILIADO = "CONCILIADO"
