import os

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import get_engine
from app.main import create_app

DB_VARS = {
    "DB_HOST": "127.0.0.1",
    "DB_PORT": "3307",
    "DB_USER": "finanzas",
    "DB_PASSWORD": "finanzas",
    "DB_NAME": "finanzas",
}

# Valores por defecto para correr los tests sin .env (el entorno/CI tiene prioridad).
for _k, _v in DB_VARS.items():
    os.environ.setdefault(_k, _v)


@pytest.fixture(autouse=True)
def _limpiar_caches():
    """Cada test arranca con Settings y engine nuevos (no depende del orden)."""
    _reset()
    yield
    _reset()


def _reset():
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_engine.cache_clear()
    get_settings.cache_clear()


@pytest.fixture
def client():
    """Cliente contra la app con la configuración real del entorno (.env / CI)."""
    with TestClient(create_app()) as c:
        yield c
