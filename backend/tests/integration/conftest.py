"""Integración contra MySQL real, SIEMPRE en una base *_test (CA-13)."""

import os

# Antes de cualquier uso de Settings: apunta a la base de tests, nunca a la de desarrollo.
_base = os.environ.get("DB_NAME", "finanzas")
os.environ["DB_NAME"] = _base if _base.endswith("_test") else f"{_base}_test"

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from alembic import command  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.session import crear_engine  # noqa: E402
from app.schemas.movimiento import MovimientoCrear  # noqa: E402
from app.schemas.tarjeta import TarjetaCrear  # noqa: E402
from app.services import movimientos, tarjetas  # noqa: E402

RAIZ = Path(__file__).parents[2]
TABLAS_DATOS = ["movimiento", "periodo_facturacion", "ingreso", "tarjeta"]


def alembic_cfg() -> Config:
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "alembic"))
    return cfg


@pytest.fixture(scope="session")
def engine_test():
    get_settings.cache_clear()
    s = get_settings()
    assert s.db_name.endswith("_test"), "los tests de integración solo corren en *_test"
    engine = crear_engine(s.database_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def esquema(engine_test):
    """Recrea el esquema completo con las migraciones reales."""
    command.downgrade(alembic_cfg(), "base")
    command.upgrade(alembic_cfg(), "head")


@pytest.fixture
def db_limpia(esquema, engine_test):
    """Borra los datos (conserva las categorías) antes de cada test."""
    with engine_test.begin() as c:
        c.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for t in TABLAS_DATOS:
            c.execute(text(f"DELETE FROM {t}"))
        c.execute(text("SET FOREIGN_KEY_CHECKS=1"))


@pytest.fixture
def api(db_limpia):
    """Cliente HTTP sobre la base de tests, vacía salvo las semillas."""
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c


@pytest.fixture
def db(db_limpia, engine_test):
    """Sesión para preparar datos con los servicios (la API es solo lectura)."""
    with Session(engine_test) as s:
        yield s


@pytest.fixture
def tarjeta(db):
    t = tarjetas.crear(db, TarjetaCrear(**TARJETA))
    db.commit()
    return t


def crear_mov(db, tarjeta, **cambios):
    datos = {
        "tarjeta_id": tarjeta.id,
        "fecha_consumo": "2026-03-06",
        "descripcion": "CAFETERIA EJEMPLO LIMA PE",
        "monto": "18.50",
        "moneda": "PEN",
        "tipo": "CONSUMO",
        "origen": "CAPTURA_APP",
        **cambios,
    }
    m = movimientos.crear(db, MovimientoCrear(**datos))
    db.commit()
    return m


TARJETA = {"alias": "Visa Demo", "banco": "Banco Demo", "ultimos_4": "0000", "dia_cierre": 10}
