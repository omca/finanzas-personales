from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Movimiento
from app.models.enums import Moneda, TipoMovimiento
from app.schemas.movimiento import MovimientoCrear
from app.services import categorias, periodos, tarjetas
from app.services.fechas import estimar_fecha_proceso


@dataclass(frozen=True)
class Filtros:
    tarjeta_id: int | None = None
    periodo_id: int | None = None
    desde: date | None = None
    hasta: date | None = None
    categoria_id: int | None = None
    sin_categoria: bool = False
    tipo: TipoMovimiento | None = None
    moneda: Moneda | None = None


def _condiciones(f: Filtros) -> list:
    c = []
    if f.tarjeta_id is not None:
        c.append(Movimiento.periodo.has(tarjeta_id=f.tarjeta_id))
    if f.periodo_id is not None:
        c.append(Movimiento.periodo_id == f.periodo_id)
    if f.desde is not None:
        c.append(Movimiento.fecha_consumo >= f.desde)
    if f.hasta is not None:
        c.append(Movimiento.fecha_consumo <= f.hasta)
    if f.categoria_id is not None:
        c.append(Movimiento.categoria_id == f.categoria_id)
    if f.sin_categoria:
        c.append(Movimiento.categoria_id.is_(None))
    if f.tipo is not None:
        c.append(Movimiento.tipo == f.tipo.value)
    if f.moneda is not None:
        c.append(Movimiento.moneda == f.moneda.value)
    return c


def listar(db: Session, f: Filtros, limit: int, offset: int) -> tuple[list[Movimiento], int]:
    cond = _condiciones(f)
    total = db.scalar(select(func.count(Movimiento.id)).where(*cond))
    q = (
        select(Movimiento)
        .where(*cond)
        .order_by(Movimiento.fecha_consumo.desc(), Movimiento.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(q)), total or 0


def crear(db: Session, datos: MovimientoCrear) -> Movimiento:
    tarjeta = tarjetas.obtener(db, datos.tarjeta_id)
    if datos.categoria_id is not None:
        categorias.obtener(db, datos.categoria_id)

    estimada = datos.fecha_proceso is None
    fecha_proceso = datos.fecha_proceso or estimar_fecha_proceso(datos.fecha_consumo)
    m = Movimiento(
        **datos.model_dump(exclude={"tarjeta_id", "fecha_proceso"}, mode="python"),
        fecha_proceso=fecha_proceso,
        fecha_proceso_estimada=estimada,
        periodo_id=periodos.obtener_o_crear(db, tarjeta, fecha_proceso).id,
    )
    db.add(m)
    db.commit()
    return m
