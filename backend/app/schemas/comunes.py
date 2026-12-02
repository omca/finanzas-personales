from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Monto = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2, examples=["18.50"])]


def Texto(maximo: int, minimo: int = 1):  # noqa: N802
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=minimo, max_length=maximo)
    ]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Salida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Pagina[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
