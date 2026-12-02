from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import no_encontrado
from app.models import Categoria


def obtener(db: Session, categoria_id: int) -> Categoria:
    if (c := db.get(Categoria, categoria_id)) is None:
        raise no_encontrado("CATEGORIA_NO_ENCONTRADA", "La categoría no existe")
    return c


def listar(db: Session) -> list[Categoria]:
    return list(db.scalars(select(Categoria).order_by(Categoria.nombre)))
