from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import conflicto, no_encontrado
from app.models import PeriodoFacturacion, Tarjeta
from app.schemas.tarjeta import TarjetaCrear


def obtener(db: Session, tarjeta_id: int) -> Tarjeta:
    if (t := db.get(Tarjeta, tarjeta_id)) is None:
        raise no_encontrado("TARJETA_NO_ENCONTRADA", "La tarjeta no existe")
    return t


def listar(db: Session) -> list[Tarjeta]:
    return list(db.scalars(select(Tarjeta).order_by(Tarjeta.alias)))


def _validar_alias(db: Session, alias: str) -> None:
    q = select(Tarjeta.id).where(Tarjeta.alias == alias)
    if db.scalar(q) is not None:
        raise conflicto("ALIAS_DUPLICADO", f"Ya existe una tarjeta con el alias '{alias}'")


def crear(db: Session, datos: TarjetaCrear) -> Tarjeta:
    _validar_alias(db, datos.alias)
    t = Tarjeta(**datos.model_dump())
    db.add(t)
    db.commit()
    return t


def periodos(db: Session, tarjeta_id: int) -> list[PeriodoFacturacion]:
    obtener(db, tarjeta_id)
    q = select(PeriodoFacturacion).where(PeriodoFacturacion.tarjeta_id == tarjeta_id)
    return list(db.scalars(q.order_by(PeriodoFacturacion.fecha_cierre.desc())))
