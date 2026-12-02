"""Hallazgo #1 del code review: MySQL acepta TCP pero nunca responde → no colgarse."""

import socket
import threading
import time

import pytest
from sqlalchemy import URL

from app.db.session import argumentos_conexion, crear_engine, db_disponible


@pytest.fixture
def servidor_mudo():
    """Servidor TCP que acepta conexiones y jamás envía nada (MySQL colgado)."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen()
    conexiones: list[socket.socket] = []
    detener = threading.Event()

    def aceptar():
        srv.settimeout(0.2)
        while not detener.is_set():
            try:
                conn, _ = srv.accept()
                conexiones.append(conn)  # se mantiene abierta, sin responder
            except TimeoutError:
                continue

    hilo = threading.Thread(target=aceptar, daemon=True)
    hilo.start()
    yield srv.getsockname()[1]
    detener.set()
    hilo.join()
    for c in conexiones:
        c.close()
    srv.close()


def test_db_colgada_se_reporta_como_no_disponible_sin_bloquear(servidor_mudo):
    url = URL.create("mysql+pymysql", "u", "p", "127.0.0.1", servidor_mudo, "x")
    engine = crear_engine(url, timeout_s=1)
    inicio = time.monotonic()
    assert db_disponible(engine) is False
    assert time.monotonic() - inicio < 5


def test_timeouts_cubren_conexion_lectura_y_escritura():
    assert argumentos_conexion(7) == {
        "connect_timeout": 7,
        "read_timeout": 7,
        "write_timeout": 7,
    }
