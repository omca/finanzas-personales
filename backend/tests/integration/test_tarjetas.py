import pytest
from pydantic import ValidationError

from app.core.errors import AppError
from app.schemas.tarjeta import TarjetaCrear
from app.services import tarjetas
from tests.integration.conftest import TARJETA, crear_mov

pytestmark = pytest.mark.integration
URL = "/api/v1/tarjetas"


def test_listar(api, tarjeta):
    assert api.get(URL).json() == [{"id": tarjeta.id, **TARJETA}]


@pytest.mark.parametrize(
    "cambio",
    [
        {"ultimos_4": "123"},
        {"ultimos_4": "12a4"},
        {"dia_cierre": 0},
        {"dia_cierre": 32},
        {"alias": " "},
    ],
)
def test_datos_invalidos(cambio):
    with pytest.raises(ValidationError):
        TarjetaCrear(**{**TARJETA, **cambio})


def test_alias_duplicado(db, tarjeta):
    with pytest.raises(AppError) as e:
        tarjetas.crear(db, TarjetaCrear(**TARJETA))
    assert e.value.code == "ALIAS_DUPLICADO"


def test_periodos_mas_reciente_primero(api, db, tarjeta):
    for f in ("2026-01-05", "2026-03-05", "2026-02-05"):
        crear_mov(db, tarjeta, fecha_consumo=f)
    r = api.get(f"{URL}/{tarjeta.id}/periodos")
    assert [p["fecha_cierre"] for p in r.json()] == ["2026-03-10", "2026-02-10", "2026-01-10"]


def test_periodos_de_tarjeta_inexistente_404(api):
    r = api.get(f"{URL}/999999/periodos")
    assert (r.status_code, r.json()["code"]) == (404, "TARJETA_NO_ENCONTRADA")


def test_periodo_guarda_totales_del_estado_de_cuenta(api, db, tarjeta):
    p = crear_mov(db, tarjeta, origen="ESTADO_CUENTA").periodo
    p.saldo_anterior_pen, p.total_facturado_pen, p.pago_minimo_usd = "100.10", "200.20", "5.00"
    db.commit()
    r = api.get(f"{URL}/{tarjeta.id}/periodos").json()[0]
    assert (r["saldo_anterior_pen"], r["total_facturado_pen"]) == ("100.10", "200.20")
    assert (r["pago_minimo_usd"], r["pago_minimo_pen"]) == ("5.00", None)
