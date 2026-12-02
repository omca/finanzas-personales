"""Reglas de fechas (R1 y R2 de la spec 001). Funciones puras, sin base de datos."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class RangoPeriodo:
    fecha_inicio: date
    fecha_cierre: date


def estimar_fecha_proceso(fecha_consumo: date) -> date:
    """R1: siguiente día hábil (lunes a viernes; sin feriados)."""
    dia = fecha_consumo + timedelta(days=1)
    while dia.weekday() >= 5:
        dia += timedelta(days=1)
    return dia


def _cierre_del_mes(anio: int, mes: int, dia_cierre: int) -> date:
    return date(anio, mes, min(dia_cierre, monthrange(anio, mes)[1]))


def _mes_anterior(anio: int, mes: int) -> tuple[int, int]:
    return (anio - 1, 12) if mes == 1 else (anio, mes - 1)


def _mes_siguiente(anio: int, mes: int) -> tuple[int, int]:
    return (anio + 1, 1) if mes == 12 else (anio, mes + 1)


def calcular_periodo(fecha_proceso: date, dia_cierre: int) -> RangoPeriodo:
    """R2: el periodo se define por la fecha de proceso; el día de cierre es inclusive."""
    anio, mes = fecha_proceso.year, fecha_proceso.month
    if fecha_proceso > _cierre_del_mes(anio, mes, dia_cierre):
        anio, mes = _mes_siguiente(anio, mes)
    cierre_anterior = _cierre_del_mes(*_mes_anterior(anio, mes), dia_cierre)
    return RangoPeriodo(
        fecha_inicio=cierre_anterior + timedelta(days=1),
        fecha_cierre=_cierre_del_mes(anio, mes, dia_cierre),
    )
