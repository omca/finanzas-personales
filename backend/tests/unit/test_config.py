"""CA-09: la configuración se lee de variables de entorno y falla claro si falta algo."""

import pytest

from app.core.config import ConfiguracionInvalida, Settings, cargar_settings
from tests.conftest import DB_VARS


def _set_env(monkeypatch, valores):
    for k in DB_VARS:
        monkeypatch.delenv(k, raising=False)
    for k, v in valores.items():
        monkeypatch.setenv(k, v)


def test_lee_variables_de_entorno(monkeypatch):
    _set_env(monkeypatch, DB_VARS)
    s = Settings()
    assert s.db_host == "127.0.0.1"
    assert s.db_port == 3307
    assert s.db_name == "finanzas"


def test_url_de_conexion_escapa_caracteres_especiales(monkeypatch):
    _set_env(monkeypatch, {**DB_VARS, "DB_PASSWORD": "p@ss:w/rd"})
    url = Settings().database_url
    assert url.drivername == "mysql+pymysql"
    assert url.password == "p@ss:w/rd"
    assert "p@ss:w/rd" not in url.render_as_string(hide_password=True)


def test_falta_variable_obligatoria_da_mensaje_claro(monkeypatch):
    faltantes = {k: v for k, v in DB_VARS.items() if k != "DB_PASSWORD"}
    _set_env(monkeypatch, faltantes)
    with pytest.raises(ConfiguracionInvalida) as exc:
        cargar_settings()
    assert "DB_PASSWORD" in str(exc.value)
