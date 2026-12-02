from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorOut(BaseModel):
    detail: str
    code: str


class AppError(Exception):
    """Error de negocio con código estable para el cliente."""

    def __init__(self, status_code: int, code: str, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail


def no_encontrado(code: str, detail: str) -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, code, detail)


def conflicto(code: str, detail: str) -> AppError:
    return AppError(status.HTTP_409_CONFLICT, code, detail)


def invalido(code: str, detail: str) -> AppError:
    return AppError(422, code, detail)


def respuestas(*codigos: int) -> dict[int, dict]:
    """Documenta en OpenAPI los errores de negocio de un endpoint."""
    return {c: {"model": ErrorOut} for c in codigos}


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, e: AppError):
        return JSONResponse({"detail": e.detail, "code": e.code}, status_code=e.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, e: RequestValidationError):
        errores = [{"loc": x["loc"], "msg": x["msg"]} for x in e.errors()]
        return JSONResponse(
            {"detail": jsonable_encoder(errores), "code": "VALIDACION"}, status_code=422
        )
