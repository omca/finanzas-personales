from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import Db
from app.models.enums import Moneda, TipoMovimiento
from app.schemas.comunes import Pagina
from app.schemas.movimiento import MovimientoOut
from app.services import movimientos

router = APIRouter(prefix="/movimientos", tags=["movimientos"])


@router.get("", response_model=Pagina[MovimientoOut])
def listar(
    db: Db,
    tarjeta_id: int | None = None,
    periodo_id: int | None = None,
    desde: Annotated[date | None, Query(description="fecha_consumo desde (inclusive)")] = None,
    hasta: Annotated[date | None, Query(description="fecha_consumo hasta (inclusive)")] = None,
    categoria_id: int | None = None,
    sin_categoria: bool = False,
    tipo: TipoMovimiento | None = None,
    moneda: Moneda | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    filtros = movimientos.Filtros(
        tarjeta_id=tarjeta_id,
        periodo_id=periodo_id,
        desde=desde,
        hasta=hasta,
        categoria_id=categoria_id,
        sin_categoria=sin_categoria,
        tipo=tipo,
        moneda=moneda,
    )
    items, total = movimientos.listar(db, filtros, limit, offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}
