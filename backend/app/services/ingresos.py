from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import invalido, no_encontrado
from app.models import Ingreso
from app.schemas.ingreso import IngresoCrear


def _vigente(db: Session, bloquear: bool = False) -> Ingreso | None:
    q = select(Ingreso).where(Ingreso.vigente_hasta.is_(None))
    return db.scalar(q.with_for_update() if bloquear else q)


def vigente(db: Session) -> Ingreso:
    if (i := _vigente(db)) is None:
        raise no_encontrado("SIN_INGRESO_VIGENTE", "No hay un ingreso vigente registrado")
    return i


def crear(db: Session, datos: IngresoCrear) -> Ingreso:
    """R3: el ingreso nuevo cierra el vigente anterior."""
    actual = _vigente(db, bloquear=True)
    if actual is not None:
        if datos.vigente_desde <= actual.vigente_desde:
            raise invalido(
                "VIGENCIA_INVALIDA",
                f"vigente_desde debe ser posterior a {actual.vigente_desde.isoformat()}",
            )
        actual.vigente_hasta = datos.vigente_desde - timedelta(days=1)
    nuevo = Ingreso(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    return nuevo
