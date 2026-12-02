from fastapi import APIRouter

from app.api.deps import Db
from app.core.errors import respuestas
from app.schemas.tarjeta import PeriodoOut, TarjetaOut
from app.services import tarjetas

router = APIRouter(prefix="/tarjetas", tags=["tarjetas"])


@router.get("", response_model=list[TarjetaOut])
def listar(db: Db):
    return tarjetas.listar(db)


@router.get("/{tarjeta_id}/periodos", response_model=list[PeriodoOut], responses=respuestas(404))
def periodos(tarjeta_id: int, db: Db):
    return tarjetas.periodos(db, tarjeta_id)
