"""CA-06 y CA-10: contra MySQL real (docker compose o servicio de CI)."""

import pytest
from alembic.config import Config

from alembic import command

pytestmark = pytest.mark.integration


def test_health_con_db_arriba_responde_200(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "db": "ok"}


def test_alembic_upgrade_head_corre_sin_error():
    command.upgrade(Config("alembic.ini"), "head")
