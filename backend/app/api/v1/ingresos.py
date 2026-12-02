from fastapi import APIRouter

from app.api.deps import Db
from app.core.errors import respuestas
from app.schemas.ingreso import IngresoOut
from app.services import ingresos

router = APIRouter(prefix="/ingresos", tags=["ingresos"])


@router.get("/vigente", response_model=IngresoOut, responses=respuestas(404))
def vigente(db: Db):
    return ingresos.vigente(db)
