# Registro de Decisiones de Limpieza (`sucio` → `limpio`)

> Cada problema detectado en `reportes/perfilado.md` se documenta acá con su nivel (**Nivel 1**: indispensable para Etapa 1 / rompe DDL estricto o mueve un KPI; **Nivel 2**: cosmético para Etapa 2), la regla aplicada y la cantidad de filas afectadas.

| Tabla | Columna / Regla | Nivel | Problema detectado | Decisión aplicada | Filas afectadas / Destino |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **Bloque 1 — Maestros comerciales y de sistema** *(ver `src/limpieza/maestros_comerciales.py` y [`notas_limpieza_maestros_comerciales.md`](notas_limpieza_maestros_comerciales.md))* | | | | | |
| `cliente` | registro de prueba (`codigo = '0'`) | 1 | 1 registro de prueba (id `4.233`, nombre `TEST`, sin zona/vendedor/lista, 13 pedidos, 0 comprobantes). *(Nota: coordinar con Preventa y pedidos por ids `4.231` y `4.232`)* | Descartar y registrar en `auditoria.descartes` ("registro de prueba (codigo 0)") | 1 descartado *(confirmar al correr en RDS)* |
| `cliente` | copias duplicadas (`codigo` + 900.000) | 1 | 85 clientes copia (ids `4.234`–`4.318`, código de 7 dígitos = código original + `900.000`, igual dirección y ruido de espacios/acentos en razón social) | Conservar original (6 dígitos) y mapear copia → original en `auditoria.mapa_duplicados` (`entidad = 'cliente'`) | 85 copias mapeadas *(confirmar al correr en RDS)* |
| `cliente` | pares homónimos (`KIOSCO GARAGE` y `GARCÍA GUSTAVO`) | 1 | 2 pares de 6 dígitos con igual razón social y dirección (`1446`/`1529` y `1886`/`1887`), pero distinto nombre comercial, teléfono, coordenadas y fecha de alta | Revisado: son clientes distintos; **no se fusionan** y pasan tal cual | 4 sin cambios |
| `cliente` | `condicion_venta` | 1 | 127 filas fuera del CHECK (`CONTADO`, `Contado`, `efectivo`, `Cta. Cte.`, `cuenta corriente`, `CTA CTE`) | Normalizar a `contado` (`efectivo` incluido) y `cuenta_corriente` | hasta 127 normalizadas *(descontando copias; confirmar al correr en RDS)* |
| `cliente` | `zona_id` nulo | 1 | 65 clientes sin zona: 64 tienen vendedor asignado (en sanos, 100 % coincide con la zona del vendedor) + 1 de prueba (`4.233`) | Completar `zona_id` desde `vendedor.zona_id` | 64 completadas *(confirmar al correr en RDS)* |
| `cliente` | `vendedor_id` nulo | 1 | 36 clientes sin vendedor: 1 de prueba (`4.233`), 28 en zonas con 1 vendedor, 7 en zonas con varios vendedores (incluye copia `4.256` del `1.210`) | Zona con 1 vendedor → asignar ese vendedor; zona con varios → moda de `sucio.pedido.vendedor_id` tras reasignar copias | 34–35 completadas *(confirmar al correr en RDS)* |
| `cliente_dia_visita`, `configuracion_crediticia` | `cliente_id` (FK y PK) | 1 | Tablas hijas de `cliente` (6.228 y 623 filas); en análisis previo no hay filas en copias ni choques de PK | Aplicar `mapa_duplicados` de `cliente`; descartar en `auditoria.descartes` cualquier huérfano o choque de PK al reasignar | 0 esperados *(confirmar al correr en RDS)* |
| `sucursal`, `zona`, `vendedor`, `chofer`, `lista_precios`, `rol`, `rol_permiso`, `usuario`, `medio_pago`, `motivo_no_compra`, `comision` | todas | 1 | Sin violaciones de DDL ni huérfanos en perfilado | Conservar y copiar sin cambios | Todas sin cambios |
| **Bloque 2 — Productos y compras** *(ver `src/limpieza/familia_producto.py`, `producto.py`, etc.)* | | | | | |
| `familia_producto` | `descripcion`, equivalencias y familias nulas en productos | 1 | 4 familias duplicadas por diferencias de denominación; 10 productos sin familia asignada | Conservar IDs canónicos 8, 13, 14 y 32; unificar 29→32, 30→14, 31→13 y 33→8. Clasificar los 10 productos según las decisiones aprobadas. | 4 familias unificadas; 10 productos clasificados; 33 familias originales → 29 canónicas. Equivalencias destinadas a `auditoria.mapa_duplicados`. |
| `marca` | `descripcion` y equivalencias por normalización | 1 | 1 duplicado: ID 111 (`Marolio`) coincide con ID 64 (`MAROLIO`) al normalizar mayúsculas | Conservar ID 64 y unificar 111→64. Registrar la equivalencia en `auditoria.mapa_duplicados`. | 114 marcas originales → 113 canónicas. Transformación validada en Python; carga en `limpio` pendiente. |
| `producto` | `peso_kg`, `unidades_por_bulto`, familias nulas y duplicados | 1 | 10 pesos negativos, 4 unidades por bulto en cero, 10 familias nulas y 6 pares duplicados | Convertir pesos negativos a positivos; reconstruir unidades desde las descripciones; asignar las familias aprobadas y unificar los seis pares conservando los IDs canónicos. | 10 pesos corregidos, 4 unidades reconstruidas, 10 productos clasificados y 6 equivalencias; 996 productos originales → 990 canónicos. Carga pendiente. |
| `bonificacion` | `producto_id`, `porcentaje_maximo`, `cantidad_minima`, `vigencia_desde`, `vigencia_hasta` | 2 | 238 nulos en `cantidad_minima` y 119 en `vigencia_hasta`, ambos campos opcionales. Sin porcentajes no positivos ni vigencias invertidas. | Conservar los valores opcionales nulos; validar porcentajes y vigencias; aplicar el mapa de equivalencias de productos. | 1.439 originales → 1.439 limpios; 0 remapeos de productos; 0 vigencias invertidas |
| `deposito` | `id`, `descripcion`, `ubicacion`, `sucursal_id` | 1 | Sin anomalías; las dos sucursales referenciadas existen. | Conservar los registros, IDs, descripciones, ubicaciones y referencias originales. | 2 originales → 2 limpios; 2 sucursales válidas |
| `compra` | `id`, `proveedor_id`, `fecha`, `numero_comprobante`, `importe_total` | 1 | Sin proveedores inexistentes, compras sin detalles ni detalles huérfanos. Los 5.173 importes coinciden con la suma de sus detalles. | Conservar todos los registros y valores originales; validar importes positivos y referencias. | 5.173 originales → 5.173 limpios; 0 correcciones; 0 diferencias de importes |
| `compra_detalle` | `id`, `compra_id`, `producto_id`, `cantidad_unidades`, `costo_unitario` | 1 | Sin compras ni productos inexistentes, cantidades o costos no positivos, valores nulos ni productos repetidos dentro de una compra. | Conservar todos los registros y remapear `producto_id` mediante el mapa de equivalencias de productos. | 125.047 originales → 125.047 limpios; 0 descartes |
| `remito_ingreso` | `id`, `proveedor_id`, `compra_id`, `deposito_id`, `fecha`, `numero_remito` | 1 | Sin referencias inexistentes, diferencias entre proveedores, fechas anteriores a la compra ni números de remito duplicados. | Conservar los registros y valores originales; validar referencias y coherencia documental. | 5.137 originales → 5.137 limpios; 0 descartes |
| `remito_detalle` | `id`, `remito_ingreso_id`, `producto_id`, `cantidad_unidades` | 1 | Sin remitos ni productos inexistentes, cantidades nulas o no positivas. Sin referencias a IDs de productos duplicados. | Conservar los registros originales; validar referencias y cantidades; aplicar el mapa de equivalencias de productos. | 121.973 originales → 121.973 limpios; 0 descartes |
| `pago_proveedor` | `id`, `proveedor_id`, `compra_id`, `fecha`, `importe`, `medio_pago_id` | 1 | Sin proveedores, compras ni medios de pago inexistentes. Sin diferencias entre proveedores de pagos y compras, importes no positivos ni pagos anteriores a la compra. | Conservar los registros originales y validar referencias, importes y fechas. | 5.801 originales → 5.801 limpios; 0 descartes |
| `proveedor` | `id`, `codigo`, `razon_social`, `cuit`, `plazo_pago_dias`, `condiciones_comerciales` | 1 | Sin códigos, razones sociales ni CUIT duplicados. CUIT con formato válido. Sin campos obligatorios vacíos ni plazos no positivos. | Conservar los registros y valores originales; validar unicidad, formato de CUIT y plazos de pago. | 26 originales → 26 limpios; 0 descartes |
| `precio_producto` | `id`, `producto_id`, `lista_precios_id`, `precio_unitario`, `precio_bulto`, `vigencia_desde`, `vigencia_hasta` | 1 | Sin referencias inexistentes, precios inválidos ni vigencias invertidas. Sin colisiones UNIQUE tras remapear productos. | Conservar los registros, remapear `producto_id` mediante `MAPA_PRODUCTOS` y conservar las vigencias finales nulas. | 138.488 originales → 138.488 limpios; 0 descartes |
| **Bloque 3 — Preventa y pedidos** *(ver `src/limpieza/preventa_pedidos.py`)* | | | | | |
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
| **Bloque 4 — Logística y stock** *(ver `src/limpieza_logistica_corregida.py`)* | | | | | |
| `movimiento_stock` | `tipo` (1) | 1 | 15 variantes de escritura que no cumplen el CHECK: son mayúsculas de los 5 valores válidos (`carga`, `ingreso_compra`, `descarga`, `ajuste`, `devolucion`) | Pasar a minúscula y quitar espacios. Lo que no encaje va a `auditoria.descartes` | 13.397 con variante (perfilado). Descartes: 0 (tabla completa) |
| `movimiento_stock` | `carga_id` (2) | 2 | 142.408 nulos (10,6 %) | Se mantiene nulo: son `ingreso_compra`, `ajuste` y `devolucion`, que no salen de una carga | 142.408. Sin anotar: el nulo es esperado |
| `reparto` | `fecha` (3) | 2 | Fechas hasta 2026-01-01, posteriores al corte del DW (2025-12-31) | Se mantienen y se anotan. Quedan fuera de `dim_fecha` | 13 en `auditoria.anomalias` |
| `descarga_detalle` | `cantidad_retornada` (4) | 2 | Retorno mayor a lo cargado para ese producto en esa carga | Se mantienen y se anotan. La cantidad cargada se suma por (descarga, producto) para no duplicar filas | 116 en `auditoria.anomalias` |
| `carga` | `importe_total` (5) | 2 | Importe igual a 0 | Se mantienen y se anotan | 5 en `auditoria.anomalias` |
| `devolucion` | `importe` (6) | 2 | Importe igual a 0 | Se mantienen y se anotan | 2 en `auditoria.anomalias` |
| `reparto` | `vehiculo` (7) | 2 | "DEPOSITO (RETIRA CLIENTE)" no es un vehículo | Pasa a nulo y se anota | 560 en `auditoria.anomalias` |
| `rechazo` | `motivo` (8) | 2 | 86 valores distintos que son 19 motivos con variantes de mayúsculas y espacios | Normalizar mayúsculas y un solo espacio. No se descarta ninguna fila | 1.271 filas cambian de forma. Sin anotar: es normalización, no error |
| **Bloque 5 — Financiero: facturación, liquidaciones y cobranzas** *(ver `src/limpieza/financiero.py`)* | | | | | |
| `comprobante` | `tipo` (CHECK) | 1 | 2.889 filas fuera del CHECK: `FCVTA` (2.366; 0 en devolución y 2.205 en imputación, mismo perfil que `FC`) y `DVVTA` (523; 0 en imputación, 398 en devolución y 463 en rechazo, mismo perfil que `NC`) | Normalizar `FCVTA` → `FC` y `DVVTA` → `NC` | 2.889 normalizadas; 0 descartes *(confirmar al correr en RDS)* |
| `comprobante` | `fecha`, `fecha_vencimiento` (formato y año corrupto) | 1 | En texto con formatos mezclados (incl. `DDMMYYYY`). `fecha`: 122 filas fuera de 2024–2025 (`2014`, `2052`, `2205`, `2502`) y 1 fecha calendario inválida (`2205-02-29`, id `24.434`, cuyo `pedido` es `2024-02-29`). `fecha_vencimiento`: 1.145 fuera de 2024–2025 + 952 nulos originales | Parsear formatos. En `fecha` corrupta: reparar conservando `MM-DD` con el año de `limpio.pedido` (`fecha_entrega` / `fecha_hora::date`); si no tiene pedido válido, descartar. En `fecha_vencimiento` corrupta: igualar a `fecha` si es `contado`, o `NULL` si es `cuenta_corriente` | 122 `fecha` y 1.145 `fecha_vencimiento` a reparar *(confirmar al correr en RDS)* |
| `comprobante` | `importe_total` (formato y basura) | 1 | En texto con 11 formas; 0 negativos, 20 ceros (válidos por `CHECK >= 0`) y 769 valores basura (`N/A`, `NULL`, `-`, vacío), 100 % con `pedido_id`. En `FC` sanas, 215.179/216.193 (99,53 %) coinciden al centavo con `pedido.importe_neto` | Parsear con `parse_monto()`. Reconstruir basura en `FC` desde `limpio.pedido.importe_neto` y en `NC` desde `sum(devolucion.importe)` (fallback `rechazo.importe_rechazado`). Irrecuperables → `auditoria.descartes` | 769 a reconstruir *(confirmar reconstruidos/descartados al correr en RDS)* |
| `comprobante` | `UNIQUE (tipo, letra, punto_venta, numero)` | 1 | 289 grupos duplicados tras normalizar `tipo` (286 antes + 3 al mapear `FCVTA`/`DVVTA`); 100 % con mismo `cliente_id` y `pedido_id` | Deduplicar conservando la fila más sana de origen (desempate por `id` mínimo) y registrar en `auditoria.mapa_duplicados` (`entidad = 'comprobante'`) | 289 duplicados mapeados *(confirmar al correr en RDS)* |
| `comprobante` | `cliente_id`, `pedido_id` (FKs) | 1 | Requiere aplicar mapas de duplicados de `cliente` y `pedido` y validar existencia en `limpio` | Remapear con `auditoria.mapa_duplicados`; descartar en `auditoria.descartes` si `cliente_id` o `pedido_id` no nulo no existe en `limpio` | *(Confirmar al correr en RDS)* |
| `liquidacion` | todas + `diferencia` (`GENERATED`) | 1 | 14.297 filas, 0 errores DDL; cuadre 100 % exacto contra `liquidacion_detalle`, `gasto` y `carga` (`0` diferencias). 5 filas sin detalle (feb-2024, `$0`) y 2 con `importe_cobrado < 0` cierran con sus detalles y `diferencia` | Copiar verificando FKs (`reparto`, `carga`, `usuario`). **Excluir `diferencia` del `COPY`** por ser `GENERATED ALWAYS AS ... STORED` | 14.297 esperadas; 0 descartes *(confirmar al correr en RDS)* |
| `liquidacion_detalle` | todas | 1 | 73.255 filas, 0 errores DDL, 0 duplicados, cuadre 100 % exacto con `liquidacion`. Los negativos en `ajuste` (1.129) y `cobro` (1.496) cierran exacto con `liquidacion.importe_cobrado` y `diferencia` | Copiar verificando FKs (`liquidacion`, `medio_pago`) y CHECK `concepto <> 'cobro' OR medio_pago_id IS NOT NULL` | 73.255 esperadas; 0 descartes *(confirmar al correr en RDS)* |
| `gasto` | todas | 1 | 12.166 filas, 0 errores DDL, 0 duplicados, cuadre 100 % exacto con `liquidacion.importe_gastos` | Copiar verificando FK `liquidacion_id` y `importe >= 0` | 12.166 esperadas; 0 descartes *(confirmar al correr en RDS)* |
| `cobranza` | `importe` (formato y basura) | 1 | En texto con 11 formas; 0 negativos, 0 ceros y 572 valores basura. El 100 % (572/572) existe en `imputacion_cobranza`, y en sanos 215.548/215.548 (100,00 %) coinciden al centavo con `importe_imputado` | Parsear con `parse_monto()` y reconstruir los 572 basura desde `sucio.imputacion_cobranza.importe_imputado` | 572 reconstruidas *(confirmar al correr en RDS)* |
| `cobranza` | `fecha` (formato y año corrupto) | 1 | En texto con formatos mezclados; 88 filas fuera de 2024–2025 (`2014`, `2052`, `2205`, `2502`, incl. `2052-02-29` = `2024-02-29`) conservando `MM-DD` real | Parsear formatos y reparar el año corrupto usando el año de `limpio.liquidacion.fecha` (fallback `limpio.comprobante.fecha`, ajustando salto dic→ene) | 88 reparadas *(confirmar al correr en RDS)* |
| `cobranza` | duplicados silenciosos (sin `UNIQUE`) | 1 | De 1.534 grupos con mismo `(comprobante_id, cliente_id, importe_imputado)`: 848 son **cuotas parciales legítimas** en fechas distintas (suman exacto el comprobante) y ~421 son **duplicados reales** que exceden el comprobante con misma fecha, liquidación, importe y medio de pago (IDs altos `225.834+`) | Tras parsear y remapear, deduplicar por `(cliente_id, liquidacion_id, fecha, importe, medio_pago_id, comprobante_id)` conservando la más sana / `id` mínimo; registrar en `auditoria.mapa_duplicados` (`entidad = 'cobranza'`). Conserva intactas las cuotas legítimas | ~421 duplicados mapeados *(confirmar al correr en RDS)* |
| `imputacion_cobranza` | `comprobante_id` huérfanos y colisiones de PK | 1 | 113 filas con `comprobante_id` entre `2.006.315` y `2.998.133` (`max(id)` real: `288.941`), más colisiones de PK `(cobranza_id, comprobante_id)` al remapear cobranzas/comprobantes duplicados | Remapear `cobranza_id` y `comprobante_id` con `auditoria.mapa_duplicados`; descartar huérfanos y colisiones en `auditoria.descartes` (`registro_id = cobranza_id:comprobante_id`) | 113 huérfanos + colisiones de duplicados *(confirmar al correr en RDS)* |

> Las filas afectadas de Preventa y pedidos salen de `src/limpieza/preventa_pedidos.py`, corrido sobre una copia local del dataset con los maestros cargados sin limpiar y un mapa de clientes de prueba. Todos los bloques confirman sus números finales al correr la limpieza completa integrada sobre la RDS.

---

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

| Qué | Por qué lo necesitamos | Detalle |
| --- | --- | --- |
| Cargar antes `carga` | `pedido.carga_id` apunta a `carga`. Hoy todas las cargas a las que apuntan los pedidos existen | — |

### Lo que otros grupos necesitan de nosotros

| Para quién | Qué | Detalle |
| --- | --- | --- |
| Facturación y cobranza (`comprobante`) y Logística (`rechazo`, `devolucion`) | Cargar antes `pedido`, porque sus tablas apuntan a ella | — |
| Los mismos | Saber qué pedidos descartamos | Descartamos 244 copias de pedidos duplicados y 35 pedidos de prueba. Hoy ningún comprobante, rechazo ni devolución apunta a ellos, pero conviene que lo controlen después de cargar |
| Facturación y cobranza | Saber que usamos `comprobante.cliente_id` (desde `sucio`) | Recuperamos el cliente de 24 pedidos huérfanos desde su comprobante |

### Orden de carga que nos afecta

1. Maestros comerciales y Productos (incluido el producto "DESCONOCIDO").
2. `reparto` y `carga` (Logística).
3. `visita` → `pedido` → `pedido_detalle` → `autorizacion_crediticia` y `autorizacion_bonificacion` (Preventa y pedidos).
4. `liquidacion` → `liquidacion_detalle`, `gasto`, `comprobante` → `cobranza` → `imputacion_cobranza` (Financiero).
5. `rechazo` y `devolucion` (Logística, usando `auditoria.mapa_duplicados` de `cliente`, `producto`, `pedido` y `comprobante`).

---

## Detalle de las decisiones del bloque 4 (logística y stock)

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
