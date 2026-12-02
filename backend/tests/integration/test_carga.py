"""Spec 002. Datos ficticios, siempre en la base *_test."""

import json
from copy import deepcopy

import pytest
from sqlalchemy import func, select

from app.carga import servicio
from app.carga.servicio import ErrorCarga, procesar
from app.models import Ingreso, Movimiento, PeriodoFacturacion, Tarjeta

pytestmark = pytest.mark.integration

CONFIG = {
    "clase": "CONFIGURACION",
    "tarjeta": {"alias": "Demo", "banco": "Banco", "ultimos_4": "0000", "dia_cierre": 10},
    "ingreso": {"monto_neto": "1000.00", "moneda": "PEN", "vigente_desde": "2026-01-01"},
}


def fila(**c):
    return {
        "fecha_consumo": "2026-03-02",
        "descripcion": "TIENDA DEMO",
        "monto": "20.00",
        "moneda": "PEN",
        "tipo": "CONSUMO",
        "categoria": None,
        **c,
    }


def captura(*filas):
    return {"clase": "CAPTURA_APP", "tarjeta": "Demo", "movimientos": list(filas)}


def estado(*filas, pen="20.00", usd="0.00", **extra):
    ceros = {"saldo_anterior": "0.00", "pago_minimo": "0.00"}
    return {
        "clase": "ESTADO_CUENTA",
        "tarjeta": "Demo",
        "fecha_cierre": "2026-03-10",
        "totales": {
            "PEN": {**ceros, "total_facturado": pen},
            "USD": {**ceros, "total_facturado": usd},
        },
        "movimientos": [{"fecha_proceso": "2026-03-04", **f} for f in filas],
        **extra,
    }


@pytest.fixture
def cfg(db):
    cargar(db, CONFIG)
    return db


def cargar(db, datos):
    return procesar(db, deepcopy(datos), guardar=True)


def movs(db):
    db.expire_all()
    return list(db.scalars(select(Movimiento).order_by(Movimiento.id)))


def contar(db, modelo=Movimiento):
    return db.scalar(select(func.count()).select_from(modelo))


# --- configuración y revisión ---


def test_configuracion_es_repetible(cfg):
    cargar(cfg, CONFIG)
    assert (contar(cfg, Tarjeta), contar(cfg, Ingreso)) == (1, 1)


def test_configuracion_distinta_de_la_misma_tarjeta_se_rechaza(cfg):
    otra = deepcopy(CONFIG)
    otra["tarjeta"]["dia_cierre"] = 15
    with pytest.raises(ErrorCarga, match="Demo"):
        cargar(cfg, otra)


def test_revisar_no_escribe(cfg):
    r = procesar(cfg, captura(fila()), guardar=False)
    assert len(r.nuevos) == 1
    assert r.advertencias  # sin categoría
    assert (contar(cfg), contar(cfg, PeriodoFacturacion)) == (0, 0)


# --- R1 capturas ---


def test_recargar_no_duplica(cfg):
    cargar(cfg, captura(fila()))
    r = cargar(cfg, captura(fila(descripcion=" tienda   demo ")))
    assert (len(r.nuevos), len(r.repetidos), contar(cfg)) == (0, 1, 1)


def test_cobros_iguales_legitimos(cfg):
    cargar(cfg, captura(fila(), fila()))
    cargar(cfg, captura(fila(), fila()))
    cargar(cfg, captura(fila()))
    assert contar(cfg) == 2


def test_solapamiento_agrega_solo_lo_nuevo(cfg):
    cargar(cfg, captura(fila(), fila(monto="5.00")))
    r = cargar(cfg, captura(fila(monto="5.00"), fila(monto="7.00")))
    assert [str(m.monto) for m in r.nuevos] == ["7.00"]
    assert contar(cfg) == 3


@pytest.mark.parametrize("c", [{"moneda": "USD"}, {"tipo": "PAGO"}, {"descripcion": "OTRA"}])
def test_diferentes_no_son_duplicados(cfg, c):
    cargar(cfg, captura(fila()))
    cargar(cfg, captura(fila(**c)))
    assert contar(cfg) == 2


# --- R2 estado de cuenta ---


def test_actualiza_captura_y_conserva_categoria(cfg):
    cargar(cfg, captura(fila(categoria="Salud")))
    r = cargar(cfg, estado(fila(descripcion="TIENDA DEMO SAC", tipo="PAGO_SERVICIO")))
    m = movs(cfg)[0]
    assert (len(r.actualizados), contar(cfg)) == (1, 1)
    assert (m.descripcion, m.tipo, m.origen) == (
        "TIENDA DEMO SAC",
        "PAGO_SERVICIO",
        "ESTADO_CUENTA",
    )
    assert (str(m.fecha_proceso), m.fecha_proceso_estimada) == ("2026-03-04", False)
    assert m.categoria.nombre == "Salud"
    assert m.periodo.estado == "CONCILIADO"
    assert str(m.periodo.total_facturado_pen) == "20.00"


def test_agrega_faltantes(cfg):
    r = cargar(cfg, estado(fila()))
    assert (len(r.nuevos), movs(cfg)[0].origen) == (1, "ESTADO_CUENTA")


def test_prefiere_la_misma_descripcion(cfg):
    cargar(cfg, captura(fila(descripcion="A", categoria="Salud"), fila(descripcion="B")))
    cargar(cfg, estado(fila(descripcion="B"), fila(descripcion="A"), pen="40.00"))
    assert {m.descripcion: m.categoria and m.categoria.nombre for m in movs(cfg)} == {
        "A": "Salud",
        "B": None,
    }


def test_trae_captura_estimada_en_el_periodo_siguiente(cfg):
    cargar(cfg, captura(fila(fecha_consumo="2026-03-10")))
    assert str(movs(cfg)[0].periodo.fecha_cierre) == "2026-04-10"
    cargar(cfg, estado(fila(fecha_consumo="2026-03-10", fecha_proceso="2026-03-10")))
    assert str(movs(cfg)[0].periodo.fecha_cierre) == "2026-03-10"


def test_sobrante_bloquea_hasta_decidir(cfg):
    sobra = fila(monto="7.00")
    cargar(cfg, captura(fila(), sobra))
    r = procesar(cfg, estado(fila()), guardar=False)
    assert len(r.bloqueos) == 1
    with pytest.raises(ErrorCarga):
        cargar(cfg, estado(fila()))
    assert all(m.origen == "CAPTURA_APP" for m in movs(cfg))


@pytest.mark.parametrize("accion", ["MOVER", "ELIMINAR"])
def test_resolver_sobrante(cfg, accion):
    cargar(cfg, captura(fila(), fila(monto="7.00")))
    d = {k: fila(monto="7.00")[k] for k in ("fecha_consumo", "descripcion", "monto", "moneda")}
    cargar(cfg, estado(fila(), sobrantes=[{**d, "accion": accion}]))
    ms = movs(cfg)
    if accion == "ELIMINAR":
        assert len(ms) == 1
    else:
        assert str(ms[1].fecha_proceso) == "2026-03-11"
        assert str(ms[1].periodo.fecha_cierre) == "2026-04-10"


def test_decision_sin_sobrante_es_error(cfg):
    d = {k: fila()[k] for k in ("fecha_consumo", "descripcion", "monto", "moneda")}
    with pytest.raises(ErrorCarga, match="sobrante"):
        cargar(cfg, estado(fila(), sobrantes=[{**d, "accion": "ELIMINAR"}]))


# --- R3 totales ---


@pytest.mark.parametrize("t", [{"pen": "20.01"}, {"pen": "19.99"}, {"usd": "0.01"}])
def test_un_centavo_impide_la_carga(cfg, t):
    with pytest.raises(ErrorCarga, match="cuadra"):
        cargar(cfg, estado(fila(), **t))
    assert (contar(cfg), contar(cfg, PeriodoFacturacion)) == (0, 0)


def test_cuadre_con_saldo_pagos_y_devoluciones(cfg):
    e = estado(
        fila(monto="100.00"),
        fila(tipo="PAGO", monto="50.00"),
        fila(tipo="DEVOLUCION", monto="10.00"),
        fila(tipo="CARGO", monto="5.00"),
        fila(moneda="USD", monto="3.00"),
        pen="95.00",
        usd="3.00",
    )
    e["totales"]["PEN"]["saldo_anterior"] = "50.00"
    cargar(cfg, e)
    assert contar(cfg) == 5


# --- R4 conciliados ---


def test_mismo_estado_no_cambia_nada(cfg):
    cargar(cfg, estado(fila()))
    r = cargar(cfg, estado(fila()))
    assert (len(r.nuevos), len(r.repetidos), contar(cfg)) == (0, 1, 1)


def test_estado_distinto_se_rechaza(cfg):
    cargar(cfg, estado(fila()))
    with pytest.raises(ErrorCarga, match="conciliado"):
        cargar(cfg, estado(fila(monto="30.00"), pen="30.00"))


def test_captura_posterior_al_estado(cfg):
    cargar(cfg, estado(fila(descripcion="NOMBRE DEL BANCO")))
    r = cargar(cfg, captura(fila()))  # mismo consumo, otra descripción
    assert len(r.repetidos) == 1
    with pytest.raises(ErrorCarga, match="conciliado"):
        cargar(cfg, captura(fila(monto="9.00")))
    assert contar(cfg) == 1


# --- errores y atomicidad ---


@pytest.mark.parametrize(
    "mala",
    [{"monto": "-1"}, {"monto": "1.005"}, {"fecha_consumo": "hoy"}, {"categoria": "No existe"}],
)
def test_error_indica_la_fila(cfg, mala):
    with pytest.raises(ErrorCarga, match="fila 2"):
        cargar(cfg, captura(fila(), fila(**mala)))
    assert contar(cfg) == 0


def test_tarjeta_inexistente(db):
    with pytest.raises(ErrorCarga, match="tarjeta"):
        cargar(db, captura(fila()))


def test_fecha_de_cierre_incorrecta(cfg):
    with pytest.raises(ErrorCarga, match="fecha_cierre"):
        cargar(cfg, estado(fila(), fecha_cierre="2026-03-11"))


def test_proceso_fuera_del_periodo(cfg):
    with pytest.raises(ErrorCarga, match="fila 1"):
        cargar(cfg, estado(fila(fecha_proceso="2026-03-11")))


def test_fallo_a_mitad_no_deja_nada(cfg, monkeypatch):
    original, n = servicio.movimientos.crear, []

    def falla(*a):
        n.append(1)
        if len(n) == 2:
            raise RuntimeError("fallo simulado")
        return original(*a)

    monkeypatch.setattr(servicio.movimientos, "crear", falla)
    with pytest.raises(RuntimeError):
        cargar(cfg, captura(fila(), fila(monto="5.00")))
    assert contar(cfg) == 0


# --- línea de comandos ---


@pytest.fixture
def cli(cfg, monkeypatch, tmp_path):
    from app.carga import __main__ as m

    monkeypatch.setattr(m, "CARGAS", tmp_path / "cargas")
    (tmp_path / "cargas").mkdir()
    respaldos = []
    monkeypatch.setattr(m, "respaldar", lambda s: respaldos.append(contar(cfg)) or "ok")

    def correr(accion, datos, ruta="cargas/a.json"):
        (tmp_path / ruta).write_text(json.dumps(datos))
        return m.main([accion, str(tmp_path / ruta)])

    correr.modulo, correr.respaldos = m, respaldos
    return correr


def test_cli_revisar_y_cargar(cli, cfg, capsys):
    assert cli("revisar", captura(fila())) == 0
    assert (contar(cfg), cli.respaldos) == (0, [])
    assert "No se guardó nada" in capsys.readouterr().out
    cfg.rollback()
    assert cli("cargar", captura(fila())) == 0
    cfg.rollback()
    assert (contar(cfg), cli.respaldos) == (1, [0])  # respaldo antes de escribir


def test_cli_rechaza_archivo_fuera_de_cargas(cli, cfg):
    assert cli("cargar", captura(fila()), ruta="otro.json") == 1
    assert contar(cfg) == 0


def test_cli_si_falla_el_respaldo_no_carga(cli, cfg, monkeypatch):
    def falla(_):
        raise ErrorCarga(["respaldo"])

    monkeypatch.setattr(cli.modulo, "respaldar", falla)
    assert cli("cargar", captura(fila())) == 1
    assert contar(cfg) == 0


def test_cli_rechaza_base_no_local(cli, cfg, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("DB_HOST", "db.example.com")
    get_settings.cache_clear()
    assert cli("cargar", captura(fila())) == 1
    assert cli.respaldos == []
