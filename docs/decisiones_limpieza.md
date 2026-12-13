# Registro de Decisiones de Limpieza (`sucio` → `limpio`)

> Cada problema detectado en `reportes/perfilado.md` se documenta acá con su nivel (**Nivel 1**: indispensable para Etapa 1 / rompe DDL estricto o mueve un KPI; **Nivel 2**: cosmético para Etapa 2), la regla aplicada y la cantidad de filas afectadas.

| Tabla | Columna / Regla | Nivel | Problema detectado | Decisión aplicada | Filas afectadas / Destino |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `familia_producto` | `descripcion` | 1 | *(Completar al correr perfilado)* | Normalizar mayúsculas y fusionar en `auditoria.mapa_duplicados` | *(Completar)* |
| `marca` | `descripcion` | 1 | *(Completar)* | Normalizar mayúsculas y fusionar en `auditoria.mapa_duplicados` | *(Completar)* |
| `cliente` | `condicion_venta`, duplicados | 1 | *(Completar)* | Unificar catálogo y reasignar duplicados | *(Completar)* |
| `producto` | `unidades_por_bulto`, duplicados | 1 | *(Completar)* | Reconstruir unidades > 0 y fusionar duplicados | *(Completar)* |
| `pedido` | `fecha_hora`, importes, `estado` | 1 | *(Completar)* | Parsear multi-formato, normalizar estados y conciliar con detalle | *(Completar)* |
| `pedido_detalle` | `unidad_medida`, `cantidad`, `subtotal` | 1 | *(Completar)* | Normalizar unidad, recalcular `cantidad_unidades` y auditar descartes | *(Completar)* |

| `movimiento_stock` | `tipo` (1) | 1 | 15 variantes de escritura que no cumplen el CHECK: son mayúsculas de los 5 valores válidos (`carga`, `ingreso_compra`, `descarga`, `ajuste`, `devolucion`) | Pasar a minúscula y quitar espacios. Lo que no encaje va a `auditoria.descartes` | 13.397 con variante (perfilado). Descartes: 0 (tabla completa) |
| `movimiento_stock` | `carga_id` (2) | 2 | 142.408 nulos (10,6 %) | Se mantiene nulo: son `ingreso_compra`, `ajuste` y `devolucion`, que no salen de una carga | 142.408. Sin anotar: el nulo es esperado |
| `reparto` | `fecha` (3) | 2 | Fechas hasta 2026-01-01, posteriores al corte del DW (2025-12-31) | Se mantienen y se anotan. Quedan fuera de `dim_fecha` | 13 en `auditoria.anomalias` |
| `descarga_detalle` | `cantidad_retornada` (4) | 2 | Retorno mayor a lo cargado para ese producto en esa carga | Se mantienen y se anotan. La cantidad cargada se suma por (descarga, producto) para no duplicar filas | 116 en `auditoria.anomalias` |
| `carga` | `importe_total` (5) | 2 | Importe igual a 0 | Se mantienen y se anotan | 5 en `auditoria.anomalias` |
| `devolucion` | `importe` (6) | 2 | Importe igual a 0 | Se mantienen y se anotan | 2 en `auditoria.anomalias` |
| `reparto` | `vehiculo` (7) | 2 | "DEPOSITO (RETIRA CLIENTE)" no es un vehículo | Pasa a nulo y se anota | 560 en `auditoria.anomalias` |
| `rechazo` | `motivo` (8) | 2 | 86 valores distintos que son 19 motivos con variantes de mayúsculas y espacios | Normalizar mayúsculas y un solo espacio. No se descarta ninguna fila | 1.271 filas cambian de forma. Sin anotar: es normalización, no error |

### Detalle de las decisiones del bloque 4 (logística y stock)

Estas notas explican el porqué de cada decisión de la tabla. Las decisiones 1 a 8 son las que aplica `src/limpieza_logistica_corregida.py`.

**1. `movimiento_stock.tipo`.** El perfilado muestra 15 variantes del tipo de movimiento. Todas son mayúsculas de los 5 valores válidos (`carga`, `ingreso_compra`, `descarga`, `ajuste`, `devolucion`). El valor `transferencia` no aparece en los datos. La suma de las variantes que no están en minúscula da 13.397, igual al perfilado. Por eso alcanza con pasar a minúscula y quitar espacios. El script también reemplaza espacios y guiones por guion bajo, por protección. Lo que no encaje en el catálogo va a `auditoria.descartes` con el valor original.

**2. `movimiento_stock.carga_id`.** Hay 142.408 nulos. Son movimientos que no salen de una carga (`ingreso_compra`, `ajuste`, `devolucion`). El nulo es el valor esperado, así que se mantiene y no se anota.

**3. `reparto.fecha`.** La fecha máxima es 2026-01-01, posterior al corte del DW (2025-12-31). Las filas se mantienen para no perder viajes, pero quedan fuera de `dim_fecha`. Se anotan en `auditoria.anomalias`.

**4. `descarga_detalle.cantidad_retornada`.** Cuando el retorno supera lo cargado para ese producto en esa carga, la fila se mantiene y se anota. Para comparar, la cantidad cargada se suma por (descarga, producto), así el cruce no duplica filas.

**5. `carga.importe_total`.** Las cargas con importe 0 se mantienen y se anotan. No se asume que sean errores: pueden ser cargas sin pedidos facturados.

**6. `devolucion.importe`.** Las devoluciones con importe 0 se mantienen y se anotan, por la misma razón que la decisión 5.

**7. `reparto.vehiculo`.** El valor "DEPOSITO (RETIRA CLIENTE)" no identifica un vehículo, sino un retiro en depósito. Se pasa a nulo y se anota. Es la única variante de ese texto en el perfilado.

**8. `rechazo.motivo`.** Es texto libre con variantes de escritura: 86 valores distintos que son 19 motivos. Por ejemplo, "NO LO QUIERE", "No Lo Quiere" y "NO  LO  QUIERE" son el mismo motivo. Se normaliza con mayúsculas y un solo espacio. No se descarta ninguna fila. Cambian de forma 1.271 filas. No se anota como anomalía, porque es normalización y no un error.

**Revisión de tablas sin reglas de limpio:**
- `carga_detalle`: sin duplicados por (carga, producto). Cantidades entre 1 y 7.680. Se copia sin cambios.
- `descarga`: el estado es siempre "cerrada". Hay 14.297 descargas para 14.345 cargas, así que 48 cargas no tienen descarga. Se documenta.
- `stock`: `cantidad_comprometida` vale 0 en todas las filas. Se documenta, no se limpia.

**Cómo se verificó:** el script se corrió sobre una copia completa de las 9 tablas del bloque, en schemas de prueba. Los conteos de arriba salen de esa corrida. No se corrió sobre `limpio` real.
