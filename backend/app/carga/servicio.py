"""Carga de datos desde la terminal (spec 002). Todo ocurre en una sola transacción."""

from collections import Counter
from dataclasses import dataclass, field
from datetime import timedelta

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.carga.esquemas import (
    Accion,
    Archivo,
    Captura,
    Configuracion,
    EstadoCuenta,
    Fila,
)
from app.models import Categoria, Ingreso, Movimiento, PeriodoFacturacion, Tarjeta
from app.models.enums import EstadoPeriodo, Moneda, OrigenMovimiento, TipoMovimiento
from app.schemas.movimiento import MovimientoCrear
from app.services import ingresos, movimientos, periodos, tarjetas
from app.services.fechas import calcular_periodo, estimar_fecha_proceso

APP, OFICIAL = OrigenMovimiento.CAPTURA_APP, OrigenMovimiento.ESTADO_CUENTA
RESTAN = {TipoMovimiento.PAGO, TipoMovimiento.DEVOLUCION}


class ErrorCarga(Exception):
    def __init__(self, errores: list[str]):
        super().__init__("\n".join(errores))
        self.errores = errores


@dataclass
class Resultado:
    nuevos: list[Fila] = field(default_factory=list)
    repetidos: list[Fila] = field(default_factory=list)
    actualizados: list[Fila] = field(default_factory=list)
    sobrantes: list[str] = field(default_factory=list)
    mensajes: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    bloqueos: list[str] = field(default_factory=list)


def procesar(db: Session, datos: dict, guardar: bool) -> Resultado:
    """Con guardar=False ejecuta lo mismo y lo deshace: la revisión muestra lo real."""
    archivo = _validar(datos)
    r = Resultado()
    try:
        if isinstance(archivo, Configuracion):
            _configurar(db, archivo, r)
        elif isinstance(archivo, Captura):
            _capturas(db, archivo, r)
        else:
            _estado_cuenta(db, archivo, r)
        if guardar and r.bloqueos:
            raise ErrorCarga(r.bloqueos)
        if guardar:
            db.commit()
        else:
            db.rollback()
    except BaseException:
        db.rollback()
        raise
    return r


def _validar(datos: dict):
    try:
        return Archivo.validate_python(datos)
    except ValidationError as e:
        errores = []
        for x in e.errors():
            loc = [str(p) for p in x["loc"][1:]]
            if len(loc) > 1 and loc[0] in ("movimientos", "sobrantes"):
                loc = [f"{loc[0]}, fila {int(loc[1]) + 1}", *loc[2:]]
            errores.append(f"{' · '.join(loc) or 'archivo'}: {x['msg']}")
        raise ErrorCarga(errores) from None


# --- configuración ---


def _configurar(db: Session, c: Configuracion, r: Resultado) -> None:
    t = db.scalar(select(Tarjeta).where(Tarjeta.alias == c.tarjeta.alias))
    if t is None:
        tarjetas.crear(db, c.tarjeta)
        r.mensajes.append(f"Tarjeta nueva: {c.tarjeta.alias}")
    elif any(getattr(t, k) != v for k, v in c.tarjeta.model_dump().items()):
        raise ErrorCarga([f"La tarjeta '{t.alias}' ya existe con otros datos"])

    i = db.scalar(select(Ingreso).where(Ingreso.vigente_hasta.is_(None)))
    if i is None or any(getattr(i, k) != v for k, v in c.ingreso.model_dump().items()):
        ingresos.crear(db, c.ingreso)
        r.mensajes.append("Ingreso nuevo")


# --- comunes ---


def _norm(texto: str) -> str:
    return " ".join(texto.upper().split())


def _clave(x) -> tuple:
    """Identifica un movimiento sin mirar su descripción."""
    return (x.fecha_consumo, str(x.moneda), x.monto, x.tipo == TipoMovimiento.PAGO)


def _tarjeta(db: Session, alias: str) -> Tarjeta:
    # Bloquea la tarjeta: dos cargas a la vez no pueden duplicar.
    t = db.scalar(select(Tarjeta).where(Tarjeta.alias == alias).with_for_update())
    if t is None:
        raise ErrorCarga([f"No existe la tarjeta '{alias}'"])
    return t


def _categorias(db: Session, filas: list[Fila], r: Resultado) -> dict[str, int]:
    ids = {c.nombre: c.id for c in db.scalars(select(Categoria))}
    errores = []
    for n, f in enumerate(filas, 1):
        if f.categoria is None:
            r.advertencias.append(f"fila {n}: sin categoría ({f.descripcion})")
        elif f.categoria not in ids:
            errores.append(f"fila {n}: no existe la categoría '{f.categoria}'")
    if errores:
        raise ErrorCarga(errores)
    return ids


def _existentes(db: Session, t: Tarjeta, filas: list[Fila]) -> list[Movimiento]:
    q = (
        select(Movimiento)
        .where(
            Movimiento.periodo.has(tarjeta_id=t.id),
            Movimiento.fecha_consumo.in_({f.fecha_consumo for f in filas}),
        )
        .order_by(Movimiento.id)
    )
    return list(db.scalars(q))


def _emparejar(filas, existentes, vale_sin_descripcion) -> list[Movimiento | None]:
    """Cada movimiento existente se usa una sola vez. Primero, descripción idéntica."""
    libres = list(existentes)
    pares: list[Movimiento | None] = [None] * len(filas)
    for exacta in (True, False):
        for i, f in enumerate(filas):
            if pares[i] is not None:
                continue
            for m in libres:
                igual = _norm(m.descripcion) == _norm(f.descripcion)
                if _clave(m) == _clave(f) and (igual if exacta else vale_sin_descripcion(m)):
                    pares[i] = m
                    libres.remove(m)
                    break
    return pares


def _crear(db: Session, t: Tarjeta, f: Fila, cats: dict[str, int], origen) -> None:
    datos = f.model_dump(exclude={"categoria"})
    movimientos.crear(
        db,
        MovimientoCrear(
            **datos,
            tarjeta_id=t.id,
            categoria_id=cats.get(f.categoria),
            origen=origen,
        ),
    )


def _periodo(db: Session, t: Tarjeta, cierre) -> PeriodoFacturacion | None:
    return db.scalar(
        select(PeriodoFacturacion).where(
            PeriodoFacturacion.tarjeta_id == t.id, PeriodoFacturacion.fecha_cierre == cierre
        )
    )


def _conciliado(db: Session, t: Tarjeta, cierre) -> bool:
    p = _periodo(db, t, cierre)
    return p is not None and p.estado == EstadoPeriodo.CONCILIADO


# --- capturas (R1, R4) ---


def _capturas(db: Session, c: Captura, r: Resultado) -> None:
    t = _tarjeta(db, c.tarjeta)
    cats = _categorias(db, c.movimientos, r)
    pares = _emparejar(
        c.movimientos, _existentes(db, t, c.movimientos), lambda m: m.origen == OFICIAL
    )
    for n, (f, par) in enumerate(zip(c.movimientos, pares, strict=True), 1):
        if par is not None:
            r.repetidos.append(f)
            continue
        cierre = calcular_periodo(estimar_fecha_proceso(f.fecha_consumo), t.dia_cierre).fecha_cierre
        if _conciliado(db, t, cierre):
            r.bloqueos.append(
                f"fila {n}: {f.descripcion} {f.moneda} {f.monto} cae en un periodo ya "
                f"conciliado ({cierre})"
            )
            continue
        _crear(db, t, f, cats, APP)
        r.nuevos.append(f)


# --- estado de cuenta (R2, R3, R4) ---


def _estado_cuenta(db: Session, e: EstadoCuenta, r: Resultado) -> None:
    t = _tarjeta(db, e.tarjeta)
    cats = _categorias(db, e.movimientos, r)
    _validar_fechas(t, e)
    _validar_totales(e)

    p = _periodo(db, t, e.fecha_cierre)
    if p is not None and p.estado == EstadoPeriodo.CONCILIADO:
        _exigir_identico(db, p, e)
        r.repetidos.extend(e.movimientos)
        r.mensajes.append("Este estado de cuenta ya estaba cargado")
        return
    if p is None:
        p = periodos.obtener_o_crear(db, t, e.fecha_cierre)

    capturas = [m for m in _existentes(db, t, e.movimientos) if m.origen == APP]
    pares = _emparejar(e.movimientos, capturas, lambda m: True)
    for f, m in zip(e.movimientos, pares, strict=True):
        if m is None:
            _crear(db, t, f, cats, OFICIAL)
            r.nuevos.append(f)
            continue
        m.descripcion, m.tipo, m.origen = f.descripcion, f.tipo.value, OFICIAL.value
        m.fecha_proceso, m.fecha_proceso_estimada = f.fecha_proceso, False
        m.periodo_id = p.id
        if m.categoria_id is None:
            m.categoria_id = cats.get(f.categoria)
        r.actualizados.append(f)
    db.flush()

    _resolver_sobrantes(db, t, p, e, r)
    for moneda in Moneda:
        x = getattr(e.totales, moneda)
        s = moneda.lower()
        setattr(p, f"saldo_anterior_{s}", x.saldo_anterior)
        setattr(p, f"total_facturado_{s}", x.total_facturado)
        setattr(p, f"pago_minimo_{s}", x.pago_minimo)
    p.estado = EstadoPeriodo.CONCILIADO.value
    db.flush()


def _validar_fechas(t: Tarjeta, e: EstadoCuenta) -> None:
    rango = calcular_periodo(e.fecha_cierre, t.dia_cierre)
    if rango.fecha_cierre != e.fecha_cierre:
        raise ErrorCarga([f"fecha_cierre no corresponde al día de cierre ({t.dia_cierre})"])
    errores = [
        f"fila {n}: fecha_proceso {f.fecha_proceso} está fuera del periodo"
        for n, f in enumerate(e.movimientos, 1)
        if not rango.fecha_inicio <= f.fecha_proceso <= rango.fecha_cierre
    ]
    if errores:
        raise ErrorCarga(errores)


def _validar_totales(e: EstadoCuenta) -> None:
    errores = []
    for moneda in Moneda:
        x = getattr(e.totales, moneda)
        calculado = x.saldo_anterior + sum(
            -f.monto if f.tipo in RESTAN else f.monto for f in e.movimientos if f.moneda == moneda
        )
        if calculado != x.total_facturado:
            errores.append(
                f"{moneda} no cuadra: calculado {calculado}, estado de cuenta "
                f"{x.total_facturado}, diferencia {calculado - x.total_facturado}"
            )
    if errores:
        raise ErrorCarga(errores)


def _exigir_identico(db: Session, p: PeriodoFacturacion, e: EstadoCuenta) -> None:
    def huella(x):
        return (*_clave(x), str(x.tipo), x.fecha_proceso, _norm(x.descripcion))

    guardados = db.scalars(select(Movimiento).where(Movimiento.periodo_id == p.id))
    iguales = Counter(map(huella, guardados)) == Counter(map(huella, e.movimientos))
    for moneda in Moneda:
        x = getattr(e.totales, moneda)
        for k, v in x.model_dump().items():
            iguales = iguales and getattr(p, f"{k}_{moneda.lower()}") == v
    if not iguales:
        raise ErrorCarga(["El periodo ya está conciliado con un estado de cuenta distinto"])


def _resolver_sobrantes(
    db: Session, t: Tarjeta, p: PeriodoFacturacion, e: EstadoCuenta, r: Resultado
) -> None:
    decisiones = list(e.sobrantes)
    q = select(Movimiento).where(Movimiento.periodo_id == p.id, Movimiento.origen == APP.value)
    for m in list(db.scalars(q.order_by(Movimiento.id))):
        texto = f"{m.fecha_consumo} {m.descripcion} {m.moneda} {m.monto}"
        d = next((d for d in decisiones if _es_sobrante(d, m)), None)
        if d is None:
            r.bloqueos.append(f"No sale en el estado de cuenta: {texto}. Elige MOVER o ELIMINAR")
            continue
        decisiones.remove(d)
        if d.accion == Accion.ELIMINAR:
            db.delete(m)
        else:
            siguiente = p.fecha_cierre + timedelta(days=1)
            nuevo = periodos.obtener_o_crear(db, t, siguiente)
            if nuevo.estado == EstadoPeriodo.CONCILIADO:
                r.bloqueos.append(f"El periodo siguiente ya está conciliado: {texto}")
                continue
            m.fecha_proceso, m.fecha_proceso_estimada = siguiente, True
            m.periodo_id = nuevo.id
        r.sobrantes.append(f"{d.accion}: {texto}")
    if decisiones:
        raise ErrorCarga([f"No hay ningún sobrante que coincida con: {d}" for d in decisiones])


def _es_sobrante(d, m: Movimiento) -> bool:
    return (d.fecha_consumo, str(d.moneda), d.monto, _norm(d.descripcion)) == (
        m.fecha_consumo,
        m.moneda,
        m.monto,
        _norm(m.descripcion),
    )
