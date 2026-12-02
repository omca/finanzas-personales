from app.schemas.comunes import Salida


class CategoriaOut(Salida):
    id: int
    nombre: str
    color: str
    excluir_de_gasto: bool
