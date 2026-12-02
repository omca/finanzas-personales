from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

TIMEOUT_DB_S = 5


def argumentos_conexion(timeout_s: int) -> dict[str, int]:
    """Sin read/write timeout, pymysql espera para siempre si MySQL acepta TCP y no responde."""
    return {
        "connect_timeout": timeout_s,
        "read_timeout": timeout_s,
        "write_timeout": timeout_s,
    }


def crear_engine(url: URL, timeout_s: int = TIMEOUT_DB_S) -> Engine:
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args=argumentos_conexion(timeout_s),
    )


@lru_cache
def get_engine() -> Engine:
    return crear_engine(get_settings().database_url)


def get_db() -> Iterator[Session]:
    with sessionmaker(bind=get_engine())() as session:
        yield session


def db_disponible(engine: Engine) -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
