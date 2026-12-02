from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import registrar_handlers


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_settings()  # CA-09: si falta configuración, la app no arranca (mensaje claro)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Finanzas Personales API", version="0.1.0", lifespan=lifespan)
    registrar_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
