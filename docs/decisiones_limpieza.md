# Registro de Decisiones de Limpieza (`sucio` → `limpio`)

> Cada problema detectado en `reportes/perfilado.md` se documenta acá con su nivel (**Nivel 1**: indispensable para Etapa 1 / rompe DDL estricto o mueve un KPI; **Nivel 2**: cosmético para Etapa 2), la regla aplicada y la cantidad de filas afectadas.

| Tabla | Columna / Regla | Nivel | Problema detectado | Decisión aplicada | Filas afectadas / Destino |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `familia_producto` | `descripcion` | 1 | *(Completar al correr perfilado)* | Normalizar mayúsculas y fusionar en `auditoria.mapa_duplicados` | *(Completar)* |
| `marca` | `descripcion` | 1 | *(Completar)* | Normalizar mayúsculas y fusionar en `auditoria.mapa_duplicados` | *(Completar)* |
| `cliente` | `condicion_venta`, duplicados | 1 | *(Completar)* | Unificar catálogo y reasignar duplicados | *(Completar)* |
| `producto` | `unidades_por_bulto`, duplicados | 1 | *(Completar)* | Reconstruir unidades > 0 y fusionar duplicados | *(Completar)* |
| `visita` | `duracion_seg` | 1 | 878 visitas con duración negativa (rompen `duracion_seg >= 0`). Sin el signo tienen la misma distribución que las normales (22–778 s contra 20–779 s; mediana 243 contra 258 s) y no vienen con otros errores | Valor absoluto: el número es correcto y el signo está invertido | 878 corregidas |
| `visita` | `cliente_id` (huérfanos) | 1 | 219 visitas apuntan a clientes inexistentes (ids 90.000–99.999, uno distinto por visita, sin relación con los reales). 102 tienen pedido | Se recupera el cliente desde el pedido de la visita (o desde el comprobante cuando el pedido también es huérfano). Control: el 90 % de las recuperadas es de la cartera del vendedor, contra el 93 % de las visitas normales. El resto se descarta en `auditoria.descartes` ("cliente inexistente, sin forma de recuperarlo") | 102 corregidas, 117 descartadas |
| `visita` | `fecha_hora` (madrugada) | 2 | 3.069 visitas entre las 0 y las 7 h, cuando el horario normal es de 8 a 19. Fuera de la hora se ven normales (misma duración, sin otros errores). La mitad son de un solo vendedor (11: 1.422; 26: 358). Incluye visitas del 1/1/2026, fuera del período | Etapa 1: se conservan como están. Etapa 2: revisar si el corrimiento es constante por vendedor y se puede corregir | 3.069 sin cambios |
| `registro_gps` | `latitud`, `longitud` | 2 | Puntos con coordenadas (0, 0): el GPS sin señal llena con ceros. Los reales están alrededor de -27,4 / -58,8. No rompen reglas de `limpio` y el GPS está fuera de alcance del dashboard | Etapa 1: se carga como está. Etapa 2: descartar o marcar esos puntos | *(Completar)* |
| `pedido` | `fecha_hora`, `fecha_entrega` (formato) | 1 | 5 formatos de fecha en texto. En las fechas con barras, el primer número supera 12 en 39.103 casos y el segundo nunca | Se leen como día/mes/año con `parse_fecha` | Todas convertidas |
| `pedido` | `fecha_hora` (año mal escrito) | 1 | ~100 pedidos con año 2014, 2052, 2205 o 2502. Día, mes y hora coherentes con la entrega (que cae al día siguiente y tiene el año correcto) | Se reemplaza solo el año por el de `fecha_entrega` (si el pedido es de diciembre y la entrega de enero, el año de la entrega menos uno) | 101 corregidas |
| `pedido` | `fecha_hora` (2026) | 1 | 1 pedido del 1/1/2026, fuera del período | Se conserva. No aparece en el dashboard porque `dim_fecha` termina el 31/12/2025 | 1 sin cambios |
| `pedido` | `fecha_entrega` (2026) | — | 456 entregas en enero de 2026 de pedidos tomados a fines de 2025 | Correcto: la entrega es posterior al período. Sin cambios | — |
| `pedido` | importes (texto basura) | 1 | `N/A`, `NULL`, `S/D`, `-` y vacíos. 1.834 pedidos con un importe roto y 5 con dos | Un importe roto: se calcula con neto = bruto − bonificación. Dos rotos: neto = suma de `subtotal` de los renglones y bruto = suma de cantidad × precio unitario (las dos reglas se cumplen en el 95–96 % de los pedidos sanos) | 1.829 con un importe roto + 5 con dos |
| `pedido` | `importe_neto` que no cierra | 1 | En 1.160 pedidos el neto no es bruto − bonificación. El bruto y la bonificación coinciden con los renglones (bruto = suma de cantidad × precio en 1.105; bonificación en 1.118); el neto coincide con la suma de subtotales solo en 13. Ej.: pedido 1012 con neto igual al bruto, sin el descuento aplicado | Se recalcula neto = bruto − bonificación | 1.160 corregidos |
| `pedido` | `importe_bonificacion` negativa | 1 | 4.084 `-0` y unos 45 de `-0,01` a `-0,07` | Valor absoluto (es ruido de formato) | 48 corregidos (los `-0` ya quedan en 0 al convertir) |
| `pedido` | importes en 0 | — | 18 pedidos entregados con neto 0: 10 bonificados al 100 % y 8 todo en cero, coherentes con sus renglones. Vienen en grupos de ids seguidos | Se conservan: son entregas sin cargo | 18 sin cambios |
| `pedido` | `numero` repetido | 1 | 244 pares con el mismo número, cliente, vendedor y fecha: pedidos cargados dos veces. La copia siempre tiene id ≥ 243.617 | Se conserva el original (id más chico), se descarta la copia y el par va a `auditoria.mapa_duplicados`. Sus renglones también se descartan | 244 descartados |
| `pedido` | `numero` con `T` | 1 | 35 pedidos con número `T…`: son todos los pedidos de 3 clientes de prueba | Se descartan ("pedido de prueba"), con sus renglones | 35 descartados |
| `pedido` | `cliente_id` (huérfanos) | 1 | 244 pedidos con clientes inexistentes (ids 90.028–99.944) | Se recupera desde la visita (220; coincide con el pedido en el 99,3 % de los sanos) o desde el comprobante (24; 99,4 %) | 244 corregidos |
| `pedido` | `vendedor_id` vacío | 1 | 732 pedidos sin vendedor (obligatorio) | Se recupera desde la visita (668; coincide en el 95 % de los sanos) o desde la cartera del cliente (64; 87 %) | 732 corregidos |
| `pedido` | `estado` | 1 | 20 variantes de mayúsculas y espacios de 4 estados | Minúscula y sin espacios. Control: los 5.797 cancelados son exactamente los pedidos sin carga | 2.437 corregidos |
| `pedido` | `condicion_venta` | 1 | `CONTADO` y `CTA CTE` fuera de los valores permitidos | `CONTADO` → `contado`, `CTA CTE` → `cuenta_corriente` | 125.305 corregidos |
| `pedido` | `origen` | 1 | Mayúsculas y 1.626 vacíos. Todo pedido con visita es `vendo` (223.185 de 223.185) | Minúscula. Vacíos con visita → `vendo`; vacíos sin visita quedan vacíos | 3.246 a minúscula + 1.478 vacíos a `vendo` |
| `pedido_detalle` | `unidad_medida` | 1 | 14 variantes (`unid`, `u`, `UN`, `bto`, `bultos`, `pal`…) | Mapeo a `unidad`, `bulto`, `pallet` | 30.373 corregidos |
| `pedido_detalle` | valores numéricos (texto basura) | 1 | ~3.800 por columna. 18.770 renglones con un valor roto y 96 con dos | Se despeja de subtotal = cantidad × precio × (1 − bonificación/100), que se cumple en el 99,4 % de los renglones sanos. Con dos rotos: se reconstruye si uno es `cantidad_unidades`; si no, se descarta | 15.114 despejados de la fórmula + 3.687 `cantidad_unidades` calculadas; 104 descartados por valores irrecuperables |
| `pedido_detalle` | `cantidad` negativa | 1 | 3.006 con subtotal positivo: con el valor absoluto la fórmula cierra | Valor absoluto | 3.202 corregidos |
| `pedido_detalle` | renglones anulados | 1 | 191 renglones con cantidad y subtotal negativos; 190 tienen al lado un renglón del mismo producto con la misma cantidad positiva. El neto del pedido ya los descuenta | Se descartan los dos renglones de cada par ("renglón anulado") y el negativo sin par | 381 descartados |
| `pedido_detalle` | `cantidad` ×100 | 1 | 740 renglones con la cantidad exactamente 100 veces la que da la fórmula (ej.: 1.100 con subtotal de 11 unidades) | Se divide por 100 | 744 corregidos |
| `pedido_detalle` | `precio_unitario` en 0 | 1 | 3.009 con subtotal positivo: el precio que da la fórmula coincide con el típico del producto (mediana del cociente 1,0). 326 con precio y subtotal en 0, que los pedidos ya cuentan como $0 | Se reconstruye el precio con la fórmula. Los de subtotal 0 se conservan: son sin cargo | 3.003 corregidos, 326 sin cambios |
| `pedido_detalle` | `porcentaje_bonificacion` fuera de 0–100 | 1 | 355 de `-10` y 1.157 de `150`, `250`, `1000`. No cierran con valor absoluto ni dividiendo por 10 o 100 | Se recalcula con la fórmula. Control: en las 24 que tienen autorización, tiene que dar el porcentaje autorizado | 1.504 corregidos |
| `pedido_detalle` | `cantidad_unidades` | 1 | ~19.900 no coinciden con cantidad × unidades por bulto (7.201 bultos con el mismo valor que la cantidad). Hay productos con `unidades_por_bulto` en 0 | Se recalcula. En productos con 0 unidades por bulto se deja el valor que viene (avisado al grupo de Productos) | 7.858 recalculadas |
| `pedido_detalle` | `pedido_id` (huérfanos) | 1 | 761 renglones, cada uno de un pedido distinto con id entre 5 y 6 millones | Se descartan | 761 descartados |
| `pedido_detalle` | `producto_id` (huérfanos) | 1 | 1.521 renglones con productos inexistentes (ids 5.002–9.994); 0,09 % de la venta | Se reasignan al producto comodín "DESCONOCIDO" (lo crea el grupo de Productos) | 1.517 corregidos |
| `pedido_detalle` | renglones de pedidos descartados | 1 | 1.534 de las copias duplicadas y 194 de los pedidos de prueba | Se descartan con su pedido | 1.728 descartados |
| `autorizacion_crediticia` | `cliente_id` distinto al del pedido | 1 | 101 casos: 90 porque el pedido apunta a un cliente duplicado, 11 porque el pedido tiene cliente huérfano | Sin cambios. Después de aplicar el mapa de clientes y las recuperaciones de `pedido`, se controla que coincidan | 101 a controlar |
| `autorizacion_crediticia` | `fecha_resolucion` anterior a la solicitud | 2 | 123 casos, de 10 a 22 h antes (lo normal: mediana 62 min, máximo 198) | Etapa 1: sin cambios. No rompe `limpio` ni se usa en KPIs | 123 sin cambios |
| `autorizacion_bonificacion` | `pedido_detalle_id` | 1 | 19 autorizaciones de renglones cuyo pedido no existe | Se descartan con su renglón | 21 descartadas |

> Las filas afectadas de Preventa y pedidos salen de `src/limpieza/preventa_pedidos.py`, corrido sobre una copia local del dataset con los maestros cargados sin limpiar y un mapa de clientes de prueba. Se vuelven a confirmar al correrlo sobre la RDS con las tablas reales de los otros grupos.

## Dependencias entre grupos: Preventa y pedidos

Sección: `visita`, `registro_gps`, `pedido`, `pedido_detalle`, `autorizacion_crediticia`, `autorizacion_bonificacion`.

Los números salen de consultas sobre `sucio`.

### Lo que necesitamos de Maestros comerciales (cliente, vendedor, usuario…)

| Qué | Por qué lo necesitamos | Detalle |
| --- | --- | --- |
| Cargar antes `vendedor`, `cliente`, `usuario` y `motivo_no_compra` | Nuestras tablas apuntan a ellas: `limpio` rechaza la carga si no están | — |
| **Mapa de clientes duplicados** (`auditoria.mapa_duplicados`, con `entidad = 'cliente'`) | Para reasignar `cliente_id` en `visita`, `pedido` y `autorizacion_crediticia` | Hay pedidos que apuntan a la copia y autorizaciones que apuntan al original. Ejemplos: 284 y 4238 (ROMERO VANESA, LOS GUARANIES 2460), 2199 y 4274 (AYALA Y CANTEROS S.R.L., SAN LUIS 1363), 3103 y 4295 (LOPEZ CLAUDIA, MITRE 816). Las copias parecen estar con ids al final de la tabla |
| **Descartar 3 clientes de prueba** | Sus 35 pedidos (números con `T`) los descartamos nosotros | 4231 "CLIENTE PRUEBA", 4232 "PRUEBA NO USAR SISTEMAS", 4233 (cliente de prueba de una actualización del sistema) |
| Saber qué hacen con los 36 clientes sin vendedor | Recuperamos el vendedor de 64 pedidos sin visita desde la cartera del cliente (`cliente.vendedor_id`) | Si les asignan vendedor, nos sirve; si quedan vacíos, esos pedidos se recuperan desde otra fuente o quedan pendientes |
| Avisarnos si descartan algún cliente | Las visitas, pedidos y autorizaciones de ese cliente quedarían huérfanos | — |

### Lo que necesitamos de Productos (producto, bonificacion…)

| Qué | Por qué lo necesitamos | Detalle |
| --- | --- | --- |
| Cargar antes `producto` y `bonificacion` | `pedido_detalle` apunta a las dos | — |
| **Crear un producto comodín con descripción exactamente "DESCONOCIDO"** en `limpio.producto`, con su familia, marca y proveedor (el script lo busca por esa descripción) | 1.521 renglones apuntan a productos que no existen (ids 5.002 a 9.994); se reasignan a ese producto | Pesan el 0,09 % de la venta |
| **Revisar los productos con `unidades_por_bulto` en 0** | Recalculamos `cantidad_unidades` = cantidad × unidades por bulto. Con 0, no se puede | Mientras tanto, en esos renglones dejamos el valor que viene |
| **Mapa de productos duplicados**, si encuentran duplicados (`entidad = 'producto'`) | Para reasignar `producto_id` en `pedido_detalle` | — |

### Lo que necesitamos de Logística (reparto, carga…)

| Qué | Por qué lo necesitamos |
| --- | --- |
| Cargar antes `carga` | `pedido.carga_id` apunta a `carga`. Hoy todas las cargas a las que apuntan los pedidos existen |

### Lo que otros grupos necesitan de nosotros

| Para quién | Qué | Detalle |
| --- | --- | --- |
| Facturación y cobranza (`comprobante`) y Logística (`rechazo`, `devolucion`) | Cargar antes `pedido`, porque sus tablas apuntan a ella | — |
| Los mismos | Saber qué pedidos descartamos | Descartamos 244 copias de pedidos duplicados y 35 pedidos de prueba. Hoy ningún comprobante, rechazo ni devolución apunta a ellos, pero conviene que lo controlen después de cargar |
| Facturación y cobranza | Saber que usamos `comprobante.cliente_id` (desde `sucio`) | Recuperamos el cliente de 24 pedidos huérfanos desde su comprobante |

### Orden de carga que nos afecta

1. Maestros comerciales y Productos (incluido el producto "DESCONOCIDO").
2. `carga` (Logística).
3. `visita` → `pedido` → `pedido_detalle` → `autorizacion_crediticia` y `autorizacion_bonificacion` (nosotros).
4. `comprobante`, `rechazo`, `devolucion` (otros grupos).
