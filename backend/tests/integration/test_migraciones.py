"""CA-01, CA-02: migraciones y semillas."""

import pytest
from sqlalchemy import inspect, text

from alembic import command
from tests.integration.conftest import alembic_cfg

pytestmark = pytest.mark.integration

TABLAS = {"tarjeta", "ingreso", "categoria", "periodo_facturacion", "movimiento"}


def test_upgrade_crea_las_tablas_con_constraints(esquema, engine_test):
    insp = inspect(engine_test)
    assert set(insp.get_table_names()) >= TABLAS
    uq = {u["name"] for u in insp.get_unique_constraints("tarjeta")}
    assert "uq_tarjeta_alias" in uq
    fks = {fk["referred_table"] for fk in insp.get_foreign_keys("movimiento")}
    assert fks == {"periodo_facturacion", "categoria"}
    checks = {c["name"] for c in insp.get_check_constraints("movimiento")}
    assert {"ck_movimiento_monto", "ck_movimiento_tipo", "ck_movimiento_moneda"} <= checks


def test_check_rechaza_monto_negativo_en_la_base(esquema, engine_test):
    with pytest.raises(Exception, match="ck_ingreso_monto_neto"), engine_test.begin() as c:
        c.execute(
            text(
                "INSERT INTO ingreso (monto_neto, moneda, vigente_desde) "
                "VALUES (-1, 'PEN', '2026-01-01')"
            )
        )


def test_semilla_10_categorias(esquema, engine_test):
    with engine_test.connect() as c:
        filas = c.execute(text("SELECT nombre, excluir_de_gasto FROM categoria")).all()
    assert len(filas) == 10
    assert [n for n, ex in filas if ex] == ["Pagos a la tarjeta"]


def test_upgrade_es_idempotente(esquema, engine_test):
    command.upgrade(alembic_cfg(), "head")
    with engine_test.connect() as c:
        n = c.execute(text("SELECT COUNT(*) FROM categoria")).scalar()
    assert n == 10


def test_downgrade_y_upgrade_completos(engine_test):
    command.downgrade(alembic_cfg(), "base")
    assert TABLAS.isdisjoint(inspect(engine_test).get_table_names())
    command.upgrade(alembic_cfg(), "head")
    assert set(inspect(engine_test).get_table_names()) >= TABLAS
