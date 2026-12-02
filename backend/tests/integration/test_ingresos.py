import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.core.errors import AppError
from app.models import Ingreso
from app.schemas.ingreso import IngresoCrear
from app.services import ingresos

pytestmark = pytest.mark.integration
URL = "/api/v1/ingresos/vigente"


def _crear(db, monto="1000.00", desde="2026-01-01", moneda="PEN"):
    i = ingresos.crear(db, IngresoCrear(monto_neto=monto, moneda=moneda, vigente_desde=desde))
    db.commit()
    return i


def test_sin_ingreso_vigente_404(api):
    r = api.get(URL)
    assert (r.status_code, r.json()["code"]) == (404, "SIN_INGRESO_VIGENTE")


def test_nuevo_ingreso_cierra_el_anterior(api, db):
    _crear(db)
    _crear(db, "1200.50", "2026-07-01")
    assert api.get(URL).json()["monto_neto"] == "1200.50"
    anterior = db.scalars(select(Ingreso).order_by(Ingreso.vigente_desde)).first()
    assert str(anterior.vigente_hasta) == "2026-06-30"


@pytest.mark.parametrize("desde", ["2026-01-01", "2025-12-31"])
def test_vigencia_no_posterior(db, desde):
    _crear(db)
    with pytest.raises(AppError) as e:
        _crear(db, "1200.00", desde)
    assert e.value.code == "VIGENCIA_INVALIDA"


@pytest.mark.parametrize("cambio", [{"monto": "0"}, {"monto": "10.123"}, {"moneda": "EUR"}])
def test_datos_invalidos(db, cambio):
    with pytest.raises(ValidationError):
        _crear(db, **cambio)
