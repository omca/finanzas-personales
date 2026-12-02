from fastapi import APIRouter

from app.api.v1 import categorias, health, ingresos, movimientos, tarjetas

api_router = APIRouter(prefix="/api/v1")
for modulo in (health, tarjetas, categorias, ingresos, movimientos):
    api_router.include_router(modulo.router)
