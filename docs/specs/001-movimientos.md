# Spec 001 — Tarjetas, categorías, ingresos y movimientos

> Estado: **IMPLEMENTADA** (solo lectura, 2026-12-02) · Fase: 1 · Depende de: `000-setup.md`, `arquitectura.md`

## Objetivo

Crear las tablas y una API de **solo lectura**. Los datos se cargan desde la terminal (Fase 2), no desde la app.

> **Datos:** el repo es público. Esta spec, los tests y las semillas usan **solo datos ficticios**. Los datos reales viven únicamente en la base de datos: MySQL local en la Mac y RDS en producción (Fase 8). Nunca van en el código, las migraciones ni los fixtures.

## Historias

- Como usuario, quiero ver mis tarjetas, periodos, categorías, ingreso y movimientos.
- Como usuario, quiero filtrar movimientos por fechas, periodo, categoría, tipo y moneda.
- Como usuario, quiero que cada gasto caiga en el periodo correcto al cargarlo.

## Modelo de datos (Fase 1)

Convenciones: PK `BIGINT UNSIGNED AUTO_INCREMENT`; `creado_en` y `actualizado_en` `DATETIME(6)` en UTC; dinero en `DECIMAL(12,2)` **siempre positivo**, con el sentido indicado por `tipo`; moneda `CHAR(3)`; enums como `VARCHAR` + `CHECK`; `utf8mb4`.

```
tarjeta 1──* periodo_facturacion 1──* movimiento *──1 categoria
ingreso (independiente)
```

![Modelo entidad-relación](../diagramas/modelo-entidad-relacion.png)

### `tarjeta`
| Columna | Tipo | Reglas |
|---|---|---|
| id | PK | |
| alias | VARCHAR(50) | obligatorio, único |
| banco | VARCHAR(50) | obligatorio |
| ultimos_4 | CHAR(4) | exactamente 4 dígitos |
| dia_cierre | TINYINT | 1–31 |

### `ingreso`
| Columna | Tipo | Reglas |
|---|---|---|
| id | PK | |
| monto_neto | DECIMAL(12,2) | > 0 |
| moneda | CHAR(3) | `PEN` · `USD` |
| vigente_desde | DATE | |
| vigente_hasta | DATE NULL | NULL = vigente |

### `categoria`
| Columna | Tipo | Reglas |
|---|---|---|
| id | PK | |
| nombre | VARCHAR(50) | UNIQUE |
| color | CHAR(7) | `#RRGGBB` |
| excluir_de_gasto | BOOLEAN | default `false` |

**Semilla:** Servicios del hogar · Transporte · Salud · Restaurantes/Ocio · Supermercado/Tiendas · Suscripciones/Educación · Seguros · Deuda y cargos bancarios · Otros · Pagos a la tarjeta (`excluir_de_gasto = true`).

### `periodo_facturacion`
| Columna | Tipo | Reglas |
|---|---|---|
| id | PK | |
| tarjeta_id | FK → tarjeta | |
| fecha_inicio | DATE | cierre anterior + 1 día |
| fecha_cierre | DATE | |
| estado | VARCHAR(10) | `ABIERTO` · `CONCILIADO` |
| total_facturado_pen / _usd | DECIMAL(12,2) NULL | del estado de cuenta |
| saldo_anterior_pen / _usd | DECIMAL(12,2) NULL | del estado de cuenta |
| pago_minimo_pen / _usd | DECIMAL(12,2) NULL | del estado de cuenta |

UNIQUE (`tarjeta_id`, `fecha_cierre`). Los periodos **no se crean por API**: el sistema los crea al asignar un movimiento.

### `movimiento`
| Columna | Tipo | Reglas |
|---|---|---|
| id | PK | |
| periodo_id | FK → periodo_facturacion | asignado por el sistema; el periodo indica la tarjeta |
| fecha_consumo | DATE | obligatoria, no futura |
| fecha_proceso | DATE | opcional; si falta, se **estima** |
| fecha_proceso_estimada | BOOLEAN | `true` si se estimó |
| descripcion | VARCHAR(255) | obligatoria (texto original) |
| monto | DECIMAL(12,2) | > 0, máx. 2 decimales |
| moneda | CHAR(3) | `PEN` · `USD` |
| tipo | VARCHAR(15) | `CONSUMO` · `PAGO_SERVICIO` · `CARGO` · `COMISION` · `INTERES` · `SEGURO` · `PAGO` · `DEVOLUCION` |
| categoria_id | FK → categoria NULL | |
| origen | VARCHAR(15) | `CAPTURA_APP` · `ESTADO_CUENTA` |

Índices: (`fecha_consumo`), (`periodo_id`), (`categoria_id`).


## Reglas de negocio

### R1 · Estimación de la fecha de proceso
Si no se envía `fecha_proceso`, se calcula como `fecha_consumo` + 1 **día hábil** (lunes a viernes; los feriados no se consideran en esta fase), y `fecha_proceso_estimada = true`.

| fecha_consumo | fecha_proceso estimada |
|---|---|
| lunes | martes |
| viernes | lunes siguiente |
| sábado | lunes |
| domingo | lunes |

### R2 · Asignación de periodo (por `fecha_proceso`)
```
cierre(año, mes) = min(dia_cierre, último día del mes)
si fecha_proceso.día <= cierre(mes de fecha_proceso) → periodo que cierra ese mes
si no                                                → periodo que cierra el mes siguiente
fecha_inicio = cierre del mes anterior + 1 día
```
Si el periodo no existe, se crea con `estado = ABIERTO`.

Ejemplos con datos ficticios:

| dia_cierre | fecha_proceso | periodo |
|---|---|---|
| 10 | 2026-03-10 | 2026-02-11 → **2026-03-10** |
| 10 | 2026-03-11 | 2026-03-11 → **2026-04-10** |
| 10 | 2026-12-15 | 2026-12-11 → **2027-01-10** (cambio de año) |
| 31 | 2026-02-28 | 2026-02-01 → **2026-02-28** (febrero corto) |
| 31 | 2026-03-01 | 2026-03-01 → **2026-03-31** |
| 30 | 2028-02-29 | 2028-01-31 → **2028-02-29** (bisiesto) |

### R3 · Ingreso vigente
Al registrar un ingreso nuevo, el anterior vigente se cierra con `vigente_hasta = nuevo.vigente_desde − 1 día`. No puede haber dos ingresos vigentes a la vez.

### R4 · Validaciones al cargar
- `fecha_proceso` no puede ser anterior a `fecha_consumo`.

## API (`/api/v1`, solo lectura)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/tarjetas` | Tarjetas |
| GET | `/tarjetas/{id}/periodos` | Periodos, el más reciente primero |
| GET | `/categorias` | Categorías en orden alfabético |
| GET | `/ingresos/vigente` | Ingreso actual, o `404` |
| GET | `/movimientos` | Lista con filtros y paginación |

**Filtros de `GET /movimientos`:** `tarjeta_id`, `periodo_id`, `desde`, `hasta` (sobre `fecha_consumo`), `categoria_id`, `sin_categoria=true`, `tipo`, `moneda`, `limit` (1–200, default 50), `offset`. Orden: `fecha_consumo` desc, `id` desc. Respuesta: `{"items": [...], "total": N, "limit": 50, "offset": 0}`.

**Formato:**
- Montos como string decimal (`"125.50"`).
- Fechas ISO-8601.
- Errores: `{"detail": "...", "code": "TARJETA_NO_ENCONTRADA"}`. Validación → `422`; inexistente → `404`; conflicto → `409`.

## Criterios de aceptación

### Migraciones y semillas
- **CA-01** `alembic upgrade head` crea las 5 tablas con sus FK, UNIQUE, CHECK e índices; `alembic downgrade base` las elimina sin errores.
- **CA-02** La semilla crea las 10 categorías. Es **idempotente**: correrla dos veces no duplica nada.
- **CA-03** Las migraciones no contienen datos reales.

### Reglas de carga (código interno)
- **CA-04** Rechaza datos inválidos: 4 dígitos, día de cierre, montos, moneda, tipo y fechas.
- **CA-05** Rechaza alias de tarjeta repetido, y tarjeta o categoría inexistente.
- **CA-07** Un ingreso nuevo cierra el anterior (R3).
- **CA-08** R1 y R2 cumplen todos los ejemplos; dos movimientos del mismo periodo comparten `periodo_id`.
- **CA-09** Los montos no pierden precisión.

### API
- **CA-10** Solo existen endpoints GET.
- **CA-11** Los filtros y la paginación de movimientos funcionan.

### Calidad
- **CA-12** Lógica pura (R1, R2) cubierta con **tests unitarios**; endpoints cubiertos con **tests de integración** contra MySQL real.
- **CA-13** Los tests de integración usan una **base de datos separada** (`finanzas_test`) y no tocan los datos de desarrollo.
- **CA-14** El OpenAPI (`/docs`) documenta todos los endpoints con sus esquemas y códigos de error.
- **CA-15** `make lint` y `make test` en verde; CI en verde.

## Fuera de alcance
- Carga de datos desde la terminal (Fase 2).
- Crear, editar o borrar desde la app.
- Asignar categorías (Fase 3).
- Evitar duplicados (Fase 2).
- Comparar con el estado de cuenta (Fase 4).
- Interfaz web (Fase 5) y dashboard/agregaciones (Fase 6).
- Login (Fase 7).
- Feriados en la estimación de la fecha de proceso.

## Definición de terminado
- Todos los CA verificados; spec marcada como **IMPLEMENTADA**.
- `git diff` revisado con el usuario antes del commit.
