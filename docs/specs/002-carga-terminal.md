# Spec 002 — Carga de datos desde la terminal

> Estado: **IMPLEMENTADA** (2026-12-02) · Fase: 2 · Depende de: `001-movimientos.md`

## Objetivo

Guardar en la base de datos los movimientos leídos de las imágenes, sin duplicarlos y con los totales verificados. La app sigue siendo de solo lectura.

## Flujo

1. El usuario pone las imágenes en `privado/images/`, con sus datos personales tapados.
2. Claude Code las lee desde la terminal y escribe un JSON en `privado/cargas/`.
3. `make revisar ARCHIVO=...` muestra qué se guardaría. **No escribe nada.**
4. El usuario aprueba.
5. `make cargar ARCHIVO=...` respalda la base y guarda **todo o nada**.

No se guardan imágenes. Las de `privado/` quedan en la Mac; el usuario decide si borrarlas. Al leerlas con Claude Code se envían a Anthropic.

## Archivos JSON (ejemplos ficticios)

**Configuración**, una sola vez o si cambia el ingreso:
```json
{
  "clase": "CONFIGURACION",
  "tarjeta": {"alias": "Demo", "banco": "Banco Demo", "ultimos_4": "0000", "dia_cierre": 10},
  "ingreso": {"monto_neto": "1000.00", "moneda": "PEN", "vigente_desde": "2026-01-01"}
}
```

**Capturas de la app**, cuando se quiera:
```json
{
  "clase": "CAPTURA_APP",
  "tarjeta": "Demo",
  "movimientos": [
    {"fecha_consumo": "2026-03-02", "descripcion": "TIENDA DEMO", "monto": "20.00",
     "moneda": "PEN", "tipo": "CONSUMO", "categoria": "Supermercado/Tiendas"}
  ]
}
```

**Estado de cuenta**, una vez al mes:
```json
{
  "clase": "ESTADO_CUENTA",
  "tarjeta": "Demo",
  "fecha_cierre": "2026-03-10",
  "totales": {
    "PEN": {"saldo_anterior": "100.00", "total_facturado": "20.00", "pago_minimo": "5.00"},
    "USD": {"saldo_anterior": "0.00", "total_facturado": "0.00", "pago_minimo": "0.00"}
  },
  "movimientos": [
    {"fecha_consumo": "2026-03-02", "fecha_proceso": "2026-03-03", "descripcion": "TIENDA DEMO",
     "monto": "20.00", "moneda": "PEN", "tipo": "CONSUMO", "categoria": null},
    {"fecha_consumo": "2026-03-05", "fecha_proceso": "2026-03-05", "descripcion": "PAGO DEMO",
     "monto": "100.00", "moneda": "PEN", "tipo": "PAGO", "categoria": "Pagos a la tarjeta"}
  ]
}
```
Los cargos sin fecha (por ejemplo, seguros) usan la fecha de cierre en ambas fechas.

## Reglas

### R1 · Duplicados entre capturas
Dos movimientos son iguales si coinciden fecha de consumo, moneda, monto, descripción (sin espacios repetidos ni mayúsculas) y si ambos son pago o no. Si el archivo trae `k` iguales y la base tiene `j`, se agregan `max(0, k − j)`.

Así se conservan los cobros repetidos de verdad y volver a cargar el archivo no duplica. Contra movimientos que ya vinieron del estado de cuenta, la comparación **ignora la descripción**, porque el banco puede escribirla distinto.

Si una fila aparece en dos imágenes de la misma carga, el JSON la incluye una sola vez; el usuario lo comprueba en la revisión.

### R2 · El estado de cuenta es la fuente oficial
Cada movimiento se busca entre las capturas sin conciliar por fecha de consumo, moneda, monto y si es pago o no. Si hay varios candidatos, se prefiere la misma descripción.
- **Coincide:** se actualiza con los datos oficiales y conserva su categoría.
- **No estaba:** se agrega.
- **Sobra una captura del periodo:** la carga se **bloquea** y el usuario decide cada caso. La decisión se escribe en el JSON del estado de cuenta:
```json
"sobrantes": [
  {"fecha_consumo": "2026-03-09", "descripcion": "TIENDA DEMO", "monto": "20.00",
   "moneda": "PEN", "accion": "MOVER"}
]
```
`MOVER` la pasa al periodo siguiente (fecha de proceso estimada: su primer día). `ELIMINAR` la borra, por ejemplo si el banco la anuló.

### R3 · Totales
Para PEN y USD, por separado:
```
saldo_anterior + cargos − pagos − devoluciones = total_facturado
```
Si no cuadra **al centavo**, no se guarda nada. Si cuadra, el periodo queda `CONCILIADO`.

### R4 · Periodos conciliados
- Volver a cargar el mismo estado de cuenta no cambia nada.
- Un estado de cuenta distinto para un periodo conciliado se rechaza.
- Una captura nueva cuya fecha estimada caiga en un periodo conciliado se bloquea.

### R5 · Categorías
Se indican por nombre. Una categoría inexistente es un error; sin categoría es una advertencia.

### R6 · Seguridad
- Solo acepta archivos dentro de `privado/cargas/`.
- Solo escribe en una base local (`127.0.0.1` o `localhost`). La carga a AWS se define en la Fase 8.
- Antes de guardar crea un respaldo en `privado/respaldos/`; si falla, no carga.

## Criterios de aceptación

- **CA-01** `revisar` no modifica la base y muestra: nuevos, repetidos, actualizados, totales por moneda y categoría, advertencias y bloqueos.
- **CA-02** `cargar` guarda todo o nada: un error a mitad no deja datos parciales.
- **CA-03** La configuración crea la tarjeta y el ingreso; repetirla no duplica.
- **CA-04** Recargar las mismas capturas agrega 0. Dos cobros iguales legítimos se conservan.
- **CA-05** Cargas que se solapan agregan solo lo nuevo.
- **CA-06** El estado de cuenta actualiza capturas, agrega faltantes y conserva categorías.
- **CA-07** Una captura sobrante bloquea la carga hasta que el usuario elija `MOVER` o `ELIMINAR`.
- **CA-08** Una diferencia de un centavo en PEN o USD impide la carga.
- **CA-09** R4 se cumple en sus tres casos.
- **CA-10** Errores de formato, montos, fechas o categorías indican qué fila corregir.
- **CA-11** Se rechazan archivos fuera de `privado/cargas/` y bases no locales.
- **CA-12** Se crea un respaldo antes de cada carga.
- **CA-13** Tests con datos ficticios en `finanzas_test`; lint y CI en verde.
- **CA-14** Prueba final con los datos reales, en la Mac: el estado de cuenta cuadra y las capturas cargan sin duplicados. Ninguna cifra real se publica.

## Sin cambios en la base
No hacen falta tablas ni columnas nuevas.

## Fuera de alcance
Leer imágenes desde la app, OCR, trabajos automáticos, carga a AWS, pantallas y aprender categorías por reglas.
