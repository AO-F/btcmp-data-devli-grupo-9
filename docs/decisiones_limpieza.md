# Registro de Decisiones de Limpieza (`sucio` → `limpio`)

> Cada problema detectado en `reportes/perfilado.md` se documenta acá con su nivel (**Nivel 1**: indispensable para Etapa 1 / rompe DDL estricto o mueve un KPI; **Nivel 2**: cosmético para Etapa 2), la regla aplicada y la cantidad de filas afectadas.

| Tabla | Columna / Regla | Nivel | Problema detectado | Decisión aplicada | Filas afectadas / Destino |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `familia_producto` | `descripcion`, equivalencias y familias nulas en productos | 1 | 4 familias duplicadas por diferencias de denominación; 10 productos sin familia asignada | Conservar IDs canónicos 8, 13, 14 y 32; unificar 29→32, 30→14, 31→13 y 33→8. Clasificar los 10 productos según las decisiones aprobadas. | 4 familias unificadas; 10 productos clasificados; 33 familias originales → 29 canónicas. Equivalencias destinadas a `auditoria.mapa_duplicados`. |
| `marca` | `descripcion` y equivalencias por normalización | 1 | 1 duplicado: ID 111 (`Marolio`) coincide con ID 64 (`MAROLIO`) al normalizar mayúsculas | Conservar ID 64 y unificar 111→64. Registrar la equivalencia en `auditoria.mapa_duplicados`. | 114 marcas originales → 113 canónicas. Transformación validada en Python; carga en `limpio` pendiente. |
| `cliente` | `condicion_venta`, duplicados | 1 | *(Completar)* | Unificar catálogo y reasignar duplicados | *(Completar)* |
| `producto` | `peso_kg`, `unidades_por_bulto`, familias nulas y duplicados | 1 | 10 pesos negativos, 4 unidades por bulto en cero, 10 familias nulas y 6 pares duplicados | Convertir pesos negativos a positivos; reconstruir unidades desde las descripciones; asignar las familias aprobadas y unificar los seis pares conservando los IDs canónicos. | 10 pesos corregidos, 4 unidades reconstruidas, 10 productos clasificados y 6 equivalencias; 996 productos originales → 990 canónicos. Carga pendiente. |
| `pedido` | `fecha_hora`, importes, `estado` | 1 | *(Completar)* | Parsear multi-formato, normalizar estados y conciliar con detalle | *(Completar)* |
| `pedido_detalle` | `unidad_medida`, `cantidad`, `subtotal` | 1 | *(Completar)* | Normalizar unidad, recalcular `cantidad_unidades` y auditar descartes | *(Completar)* |
| `bonificacion` | `producto_id`, `porcentaje_maximo`, `cantidad_minima`, `vigencia_desde`, `vigencia_hasta` | 2 | 238 nulos en `cantidad_minima` y 119 en `vigencia_hasta`, ambos campos opcionales. Sin porcentajes no positivos ni vigencias invertidas. | Conservar los valores opcionales nulos; validar porcentajes y vigencias; aplicar el mapa de equivalencias de productos. | 1.439 originales → 1.439 limpios; 0 remapeos de productos; 0 vigencias invertidas |
| `deposito` | `id`, `descripcion`, `ubicacion`, `sucursal_id` | 1 | Sin anomalías; las dos sucursales referenciadas existen. | Conservar los registros, IDs, descripciones, ubicaciones y referencias originales. | 2 originales → 2 limpios; 2 sucursales válidas |~
| `compra` | `id`, `proveedor_id`, `fecha`, `numero_comprobante`, `importe_total` | 1 | Sin proveedores inexistentes, compras sin detalles ni detalles huérfanos. Los 5.173 importes coinciden con la suma de sus detalles. | Conservar todos los registros y valores originales; validar importes positivos y referencias. | 5.173 originales → 5.173 limpios; 0 correcciones; 0 diferencias de importes |
| `compra_detalle` | `id`, `compra_id`, `producto_id`, `cantidad_unidades`, `costo_unitario` | 1 | Sin compras ni productos inexistentes, cantidades o costos no positivos, valores nulos ni productos repetidos dentro de una compra. | Conservar todos los registros y remapear `producto_id` mediante el mapa de equivalencias de productos. | 125.047 originales → 125.047 limpios; 0 descartes |
| `remito_ingreso` | `id`, `proveedor_id`, `compra_id`, `deposito_id`, `fecha`, `numero_remito` | 1 | Sin referencias inexistentes, diferencias entre proveedores, fechas anteriores a la compra ni números de remito duplicados. | Conservar los registros y valores originales; validar referencias y coherencia documental. | 5.137 originales → 5.137 limpios; 0 descartes |
| `remito_detalle` | `id`, `remito_ingreso_id`, `producto_id`, `cantidad_unidades` | 1 | Sin remitos ni productos inexistentes, cantidades nulas o no positivas. Sin referencias a IDs de productos duplicados. | Conservar los registros originales; validar referencias y cantidades; aplicar el mapa de equivalencias de productos. | 121.973 originales → 121.973 limpios; 0 descartes |
| `pago_proveedor` | `id`, `proveedor_id`, `compra_id`, `fecha`, `importe`, `medio_pago_id` | 1 | Sin proveedores, compras ni medios de pago inexistentes. Sin diferencias entre proveedores de pagos y compras, importes no positivos ni pagos anteriores a la compra. | Conservar los registros originales y validar referencias, importes y fechas. | 5.801 originales → 5.801 limpios; 0 descartes |
| `proveedor` | `id`, `codigo`, `razon_social`, `cuit`, `plazo_pago_dias`, `condiciones_comerciales` | 1 | Sin códigos, razones sociales ni CUIT duplicados. CUIT con formato válido. Sin campos obligatorios vacíos ni plazos no positivos. | Conservar los registros y valores originales; validar unicidad, formato de CUIT y plazos de pago. | 26 originales → 26 limpios; 0 descartes |
| `precio_producto` | `id`, `producto_id`, `lista_precios_id`, `precio_unitario`, `precio_bulto`, `vigencia_desde`, `vigencia_hasta` | 1 | Sin referencias inexistentes, precios inválidos ni vigencias invertidas. Sin colisiones UNIQUE tras remapear productos. | Conservar los registros, remapear `producto_id` mediante `MAPA_PRODUCTOS` y conservar las vigencias finales nulas. | 138.488 originales → 138.488 limpios; 0 descartes |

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
