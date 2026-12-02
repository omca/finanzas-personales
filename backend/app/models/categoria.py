from sqlalchemy import CHAR, Boolean, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import PK, Auditoria, Base


class Categoria(Auditoria, Base):
    __tablename__ = "categoria"

    id: Mapped[PK]
    nombre: Mapped[str] = mapped_column(String(50), unique=True)
    color: Mapped[str] = mapped_column(CHAR(7))
    excluir_de_gasto: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
