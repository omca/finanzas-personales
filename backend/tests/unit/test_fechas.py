"""R1 (fecha de proceso estimada) y R2 (asignación de periodo). Funciones puras."""

from datetime import date

import pytest

from app.services.fechas import calcular_periodo, estimar_fecha_proceso


@pytest.mark.parametrize(
    ("consumo", "esperada"),
    [
        (date(2026, 3, 2), date(2026, 3, 3)),  # lunes → martes
        (date(2026, 3, 5), date(2026, 3, 6)),  # jueves → viernes
        (date(2026, 3, 6), date(2026, 3, 9)),  # viernes → lunes
        (date(2026, 3, 7), date(2026, 3, 9)),  # sábado → lunes
        (date(2026, 3, 8), date(2026, 3, 9)),  # domingo → lunes
        (date(2026, 12, 31), date(2027, 1, 1)),  # cambio de año (sin feriados)
    ],
)
def test_r1_estima_siguiente_dia_habil(consumo, esperada):
    assert estimar_fecha_proceso(consumo) == esperada


@pytest.mark.parametrize(
    ("dia_cierre", "proceso", "inicio", "cierre"),
    [
        (10, date(2026, 3, 10), date(2026, 2, 11), date(2026, 3, 10)),
        (10, date(2026, 3, 11), date(2026, 3, 11), date(2026, 4, 10)),
        (10, date(2026, 12, 15), date(2026, 12, 11), date(2027, 1, 10)),
        (10, date(2027, 1, 5), date(2026, 12, 11), date(2027, 1, 10)),
        (31, date(2026, 2, 28), date(2026, 2, 1), date(2026, 2, 28)),
        (31, date(2026, 3, 1), date(2026, 3, 1), date(2026, 3, 31)),
        (30, date(2028, 2, 29), date(2028, 1, 31), date(2028, 2, 29)),
        (30, date(2028, 3, 1), date(2028, 3, 1), date(2028, 3, 30)),
        (1, date(2026, 3, 1), date(2026, 2, 2), date(2026, 3, 1)),
    ],
)
def test_r2_periodo_por_fecha_de_proceso(dia_cierre, proceso, inicio, cierre):
    p = calcular_periodo(proceso, dia_cierre)
    assert (p.fecha_inicio, p.fecha_cierre) == (inicio, cierre)


@pytest.mark.parametrize("dia_cierre", [1, 10, 15, 28, 29, 30, 31])
def test_r2_los_periodos_cubren_todos_los_dias_sin_huecos_ni_solapes(dia_cierre):
    """Propiedad: cada día de 2027-2028 cae en exactamente un periodo, contiguo al siguiente."""
    dia = date(2027, 1, 1)
    anterior = calcular_periodo(dia, dia_cierre)
    while dia <= date(2028, 12, 31):
        p = calcular_periodo(dia, dia_cierre)
        assert p.fecha_inicio <= dia <= p.fecha_cierre
        if p != anterior:
            assert p.fecha_inicio == date.fromordinal(anterior.fecha_cierre.toordinal() + 1)
            anterior = p
        dia = date.fromordinal(dia.toordinal() + 1)
