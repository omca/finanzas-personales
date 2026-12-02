"""Importa todos los modelos para que Base.metadata esté completa (Alembic)."""

from app.db.base import Base
from app.models.categoria import Categoria
from app.models.ingreso import Ingreso
from app.models.movimiento import Movimiento
from app.models.periodo import PeriodoFacturacion
from app.models.tarjeta import Tarjeta

__all__ = ["Base", "Categoria", "Ingreso", "Movimiento", "PeriodoFacturacion", "Tarjeta"]
