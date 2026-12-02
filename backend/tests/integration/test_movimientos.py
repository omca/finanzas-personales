"""Reglas de creación (servicio) y lectura (API). Datos ficticios."""

from datetime import date, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.core.errors import AppError
from app.models import Categoria, Movimiento
from app.schemas.tarjeta import TarjetaCrear
from app.services import tarjetas
from tests.integration.conftest import TARJETA, crear_mov

pytestmark = pytest.mark.integration
URL = "/api/v1/movimientos"


def _items(api, **params):
    return api.get(URL, params=params).json()["items"]


def _ids(api, **params):
    return [m["id"] for m in _items(api, **params)]


def test_sin_fecha_proceso_se_estima(api, db, tarjeta):
    crear_mov(db, tarjeta)  # viernes -> lunes
    m = _items(api)[0]
    assert (m["fecha_proceso"], m["fecha_proceso_estimada"]) == ("2026-03-09", True)
    assert m["periodo"]["fecha_cierre"] == "2026-03-10"


def test_consumo_en_dia_de_cierre_va_al_periodo_siguiente(db, tarjeta):
    m = crear_mov(db, tarjeta, fecha_consumo="2026-03-10")
    assert str(m.periodo.fecha_cierre) == "2026-04-10"


def test_con_fecha_proceso_se_respeta(db, tarjeta):
    m = crear_mov(db, tarjeta, fecha_proceso="2026-03-12")
    assert (str(m.fecha_proceso), m.fecha_proceso_estimada) == ("2026-03-12", False)


def test_mismo_periodo_comparte_id(db, tarjeta):
    a = crear_mov(db, tarjeta, fecha_consumo="2026-02-20")
    assert a.periodo_id == crear_mov(db, tarjeta, fecha_consumo="2026-03-02").periodo_id


@pytest.mark.parametrize(
    "cambio",
    [
        {"monto": "0"},
        {"monto": "-1.00"},
        {"monto": "1.005"},
        {"monto": "99999999999.00"},
        {"moneda": "EUR"},
        {"tipo": "REGALO"},
        {"origen": "MANUAL"},
        {"descripcion": "  "},
        {"fecha_consumo": (date.today() + timedelta(days=3)).isoformat()},
        {"fecha_proceso": "2026-03-01"},
    ],
)
def test_datos_invalidos(db, tarjeta, cambio):
    with pytest.raises(ValidationError):
        crear_mov(db, tarjeta, **cambio)


@pytest.mark.parametrize(
    ("campo", "code"),
    [("tarjeta_id", "TARJETA_NO_ENCONTRADA"), ("categoria_id", "CATEGORIA_NO_ENCONTRADA")],
)
def test_referencia_inexistente(db, tarjeta, campo, code):
    with pytest.raises(AppError) as e:
        crear_mov(db, tarjeta, **{campo: 999999})
    assert e.value.code == code


def test_montos_sin_perdida_de_precision(api, db, tarjeta):
    crear_mov(db, tarjeta, monto="0.10")
    crear_mov(db, tarjeta, monto="0.20")
    assert str(db.scalar(select(func.sum(Movimiento.monto)))) == "0.30"
    assert sorted(m["monto"] for m in _items(api)) == ["0.10", "0.20"]


@pytest.fixture
def varios(db, tarjeta):
    cat = db.scalars(select(Categoria).order_by(Categoria.id)).first()
    a = crear_mov(db, tarjeta, fecha_consumo="2026-01-15", categoria_id=cat.id)
    b = crear_mov(db, tarjeta, fecha_consumo="2026-02-15", moneda="USD")
    c = crear_mov(db, tarjeta, fecha_consumo="2026-03-02", tipo="PAGO")
    return a, b, c, cat


def test_filtros_y_orden(api, tarjeta, varios):
    a, b, c, cat = varios
    assert _ids(api) == [c.id, b.id, a.id]
    assert _ids(api, desde="2026-02-01") == [c.id, b.id]
    assert _ids(api, hasta="2026-02-15") == [b.id, a.id]
    assert _ids(api, moneda="USD") == [b.id]
    assert _ids(api, tipo="PAGO") == [c.id]
    assert _ids(api, categoria_id=cat.id) == [a.id]
    assert _items(api, categoria_id=cat.id)[0]["categoria"]["nombre"] == cat.nombre
    assert _ids(api, sin_categoria=True) == [c.id, b.id]
    assert _ids(api, periodo_id=a.periodo_id) == [a.id]
    assert _ids(api, tarjeta_id=tarjeta.id, desde="2026-02-01", moneda="PEN") == [c.id]
    assert _ids(api, tarjeta_id=999999) == []
    assert _items(api)[0]["periodo"]["tarjeta_id"] == tarjeta.id


def test_filtra_por_la_tarjeta_del_periodo(api, db, tarjeta):
    otra = tarjetas.crear(db, TarjetaCrear(**{**TARJETA, "alias": "Otra"}))
    a, b = crear_mov(db, tarjeta), crear_mov(db, otra)
    assert _ids(api, tarjeta_id=tarjeta.id) == [a.id]
    assert _ids(api, tarjeta_id=otra.id) == [b.id]


def test_paginacion(api, varios):
    a, b, _, _ = varios
    r = api.get(URL, params={"limit": 2, "offset": 1}).json()
    assert (r["total"], [m["id"] for m in r["items"]]) == (3, [b.id, a.id])


@pytest.mark.parametrize("limit", [0, 201])
def test_limit_fuera_de_rango_422(api, limit):
    r = api.get(URL, params={"limit": limit})
    assert (r.status_code, r.json()["code"]) == (422, "VALIDACION")


def test_la_api_es_solo_lectura(api):
    paths = api.get("/openapi.json").json()["paths"]
    assert {m for ops in paths.values() for m in ops} == {"get"}
    assert set(paths) == {
        "/api/v1/health",
        "/api/v1/tarjetas",
        "/api/v1/tarjetas/{tarjeta_id}/periodos",
        "/api/v1/categorias",
        "/api/v1/ingresos/vigente",
        "/api/v1/movimientos",
    }
