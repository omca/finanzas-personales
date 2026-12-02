"""CA-07 y CA-08: health con la base caída y documentación OpenAPI."""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.db.session import get_engine
from app.main import create_app


def _app_con_db_caida():
    app = create_app()
    # Puerto 1 en localhost: conexión rechazada inmediatamente.
    engine_caido = create_engine(
        "mysql+pymysql://u:p@127.0.0.1:1/x", connect_args={"connect_timeout": 1}
    )
    app.dependency_overrides[get_engine] = lambda: engine_caido
    return app


def test_health_con_db_caida_responde_503():
    with TestClient(_app_con_db_caida()) as c:
        r = c.get("/api/v1/health")
    assert r.status_code == 503
    assert r.json() == {"status": "degraded", "db": "error"}


def test_api_sigue_viva_despues_de_fallo_de_db():
    with TestClient(_app_con_db_caida()) as c:
        c.get("/api/v1/health")
        r = c.get("/api/v1/health")
    assert r.status_code == 503


def test_openapi_disponible():
    with TestClient(create_app()) as c:
        assert c.get("/docs").status_code == 200
        assert "/api/v1/health" in c.get("/openapi.json").json()["paths"]
