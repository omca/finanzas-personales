from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import PeriodoFacturacion, Tarjeta
from app.services.fechas import calcular_periodo


def obtener_o_crear(db: Session, tarjeta: Tarjeta, fecha_proceso: date) -> PeriodoFacturacion:
    """R2: periodo que corresponde a la fecha de proceso; se crea ABIERTO si no existe."""
    rango = calcular_periodo(fecha_proceso, tarjeta.dia_cierre)
    q = select(PeriodoFacturacion).where(
        PeriodoFacturacion.tarjeta_id == tarjeta.id,
        PeriodoFacturacion.fecha_cierre == rango.fecha_cierre,
    )
    if (p := db.scalar(q)) is not None:
        return p
    try:
        with db.begin_nested():
            p = PeriodoFacturacion(
                tarjeta_id=tarjeta.id,
                fecha_inicio=rango.fecha_inicio,
                fecha_cierre=rango.fecha_cierre,
            )
            db.add(p)
        return p
    except IntegrityError:  # otra petición lo creó al mismo tiempo
        # FOR UPDATE: lee lo último confirmado aunque la transacción sea REPEATABLE READ.
        return db.scalars(q.with_for_update()).one()
