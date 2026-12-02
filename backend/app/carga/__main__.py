"""make revisar / make cargar ARCHIVO=privado/cargas/xxx.json"""

import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.carga.servicio import ErrorCarga, Resultado, procesar
from app.core.config import ConfiguracionInvalida, Settings, get_settings
from app.core.errors import AppError
from app.db.session import crear_engine
from app.models.enums import TipoMovimiento

RAIZ = Path(__file__).parents[3]
CARGAS = RAIZ / "privado" / "cargas"
RESPALDOS = RAIZ / "privado" / "respaldos"
USO = "Uso: python -m app.carga revisar|cargar ARCHIVO"


def leer(ruta: Path) -> dict:
    ruta = ruta.resolve()
    if not ruta.is_relative_to(CARGAS.resolve()):
        raise ErrorCarga(["El archivo debe estar dentro de privado/cargas/"])
    try:
        return json.loads(ruta.read_text(encoding="utf-8"), parse_float=Decimal)
    except (OSError, ValueError) as e:
        raise ErrorCarga([f"No se pudo leer el archivo: {e}"]) from None


def respaldar(s: Settings) -> Path:
    r = subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "sh", "-c",
         'exec mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" --no-tablespaces '
         '--single-transaction "$1"', "sh", s.db_name],
        cwd=RAIZ, capture_output=True,
    )  # fmt: skip
    if r.returncode != 0 or b"Dump completed" not in r.stdout:
        raise ErrorCarga(["Falló el respaldo: no se cargó nada. ¿Está corriendo `make up`?"])
    RESPALDOS.mkdir(mode=0o700, parents=True, exist_ok=True)
    destino = RESPALDOS / f"{s.db_name}-{datetime.now():%Y%m%d-%H%M%S-%f}.sql"
    destino.touch(mode=0o600)
    destino.write_bytes(r.stdout)
    return destino


def mostrar(r: Resultado) -> None:
    for titulo, filas in (
        ("Nuevos", r.nuevos),
        ("Actualizados", r.actualizados),
        ("Repetidos (no se duplican)", r.repetidos),
    ):
        print(f"\n{titulo}: {len(filas)}")
        for f in filas:
            print(
                f"  {f.fecha_consumo}  {f.moneda} {f.monto:>10}  {f.tipo:<13} "
                f"{f.descripcion[:40]:<40} {f.categoria or '-'}"
            )
    for titulo, textos in (
        ("Sobrantes resueltos", r.sobrantes),
        ("Avisos", r.mensajes + r.advertencias),
        ("BLOQUEOS", r.bloqueos),
    ):
        if textos:
            print(f"\n{titulo}:", *textos, sep="\n  - ")

    total = defaultdict(Decimal)
    for f in r.nuevos + r.actualizados:
        if f.tipo != TipoMovimiento.PAGO:
            signo = -1 if f.tipo == TipoMovimiento.DEVOLUCION else 1
            total[(str(f.moneda), f.categoria or "Sin categoría")] += signo * f.monto
            total[(str(f.moneda), "TOTAL")] += signo * f.monto
    if total:
        print("\nGasto por categoría (según el archivo, sin pagos):")
        for (moneda, cat), v in sorted(total.items()):
            print(f"  {moneda} {v:>10}  {cat}")


def main(args: list[str]) -> int:
    if len(args) != 2 or args[0] not in ("revisar", "cargar"):
        print(USO)
        return 2
    guardar = args[0] == "cargar"
    try:
        datos = leer(Path(args[1]))
        s = get_settings()
        if s.db_host not in ("127.0.0.1", "localhost"):
            raise ErrorCarga(["Solo se puede cargar en la base local"])
        engine = crear_engine(s.database_url)
        try:
            with Session(engine) as db:
                r = procesar(db, datos, guardar=False)
                mostrar(r)
                if not guardar:
                    print("\nNo se guardó nada (revisión).")
                    return 1 if r.bloqueos else 0
                if r.bloqueos:
                    raise ErrorCarga(["Hay bloqueos por resolver"])
                print(f"\nRespaldo: {respaldar(s)}")
                procesar(db, datos, guardar=True)
        finally:
            engine.dispose()
    except (ErrorCarga, ConfiguracionInvalida, AppError) as e:
        print(f"\nERROR, no se guardó nada:\n{e}")
        return 1
    print("\nCarga guardada.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
