# Controles de calidad y conciliación (`sucio` → `limpio`)

Generado el 2026-12-14 07:11 con `src/controles.py` (51.0 segundos). Estado global: **APROBADO**.

Este informe verifica los tres controles definidos en la Fase 8 del plan: (1) carga completa en el DDL estricto de `limpio` con conciliación exacta de filas contra `auditoria`, (2) conciliación de totales e invariantes de negocio (venta neta mensual, pedidos vs detalle, ecuación contable de liquidaciones, cobranzas, fechas, pesos e higiene Nivel 2), y (3) muestra comparativa `sucio` vs `limpio` para revisión humana.

## 1. Resumen de invariantes de calidad

| Control | Esperado | Observado | Estado |
| --- | ---: | ---: | :---: |
| Tablas de `limpio` con conciliación contable exacta (`Dif = 0`) | 47 | 47 | OK |
| Pedidos donde `sum(detalle.subtotal)` supera `pedido.importe_neto` (> $1) | 0 | 0 | OK |
| Liquidaciones que incumplen la ecuación contable interna | 0 | 0 | OK |
| Liquidaciones desfasadas contra `liquidacion_detalle`, `gasto` o `carga` (> $0,01) | 0 | 0 | OK |
| Comprobantes sobreimputados (`sum(imputado) > importe_total + $0,02`) | 0 | 0 | OK |
| Cobranzas con fecha anterior a su comprobante | 0 | 0 | OK |
| Cobranzas de reparto desfasadas > 5 días de su liquidación | 0 | 0 | OK |
| Pedidos con `fecha_entrega < fecha_hora::date` | 0 | 0 | OK |
| Productos activos con `peso_kg <= 0` o `unidades_por_bulto <= 0` | 0 | 0 | OK |
| Marcas duplicadas tras normalización alfanumérica | 0 | 0 | OK |
| Familias de producto duplicadas tras normalización | 0 | 0 | OK |
| Fechas o montos clave en `NULL` (`pedido`, `detalle`, `comprobante`, `vto`, `cobranza`) | 0 | 0 | OK |
| Clientes con encoding UTF-8 roto (`Ã` / `ã`) | 0 | 0 | OK |
| Clientes con `razon_social` sin normalizar (mayúsculas/espacios) | 0 | 0 | OK |
| Categorías distintas en `cliente.condicion_fiscal` | 4 | 4 | OK |
| Clientes con `cuit` fuera del formato `XX-XXXXXXXX-X` | 0 | 0 | OK |
| Clientes con coordenadas en `(0, 0)`, positivas o invertidas | 0 | 0 | OK |
| Productos con `descripcion` sin normalizar (mayúsculas/espacios) | 0 | 0 | OK |
| Puntos en `registro_gps` con `(0, 0)` o duplicados exactos | 0 | 0 | OK |

### Coherencia cabecera vs detalle en `limpio.pedido`

- Total de pedidos en `limpio.pedido`: **243.581**.
- Pedidos con `sum(detalle.subtotal)` > `pedido.importe_neto` (+$1): **0**.
- Pedidos donde cabecera y detalle coinciden dentro de $1: **243.492** (99.96 %).
- Pedidos donde `pedido.importe_neto` supera `sum(detalle.subtotal)` (+$1): **89** (de ellos, **76** tuvieron renglones anulados o con dos valores irrecuperables descartados en `auditoria.descartes`; el resto corresponde a diferencias de cabecera de origen).

## 2. Conciliación contable de las 47 tablas

Ecuación verificada en cada tabla: `sucio − descartes − duplicados + extra = limpio` (`Dif = 0`). En `producto`, `extra = +1` corresponde al registro comodín `DESCONOCIDO` (`id = 997`, `activo = false`).

| Tabla | `sucio` | `auditoria.descartes` | `auditoria.mapa_duplicados` | Extra | `limpio` | Dif |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `autorizacion_bonificacion` | 37.267 | 2 | 0 | 0 | 37.265 | 0 |
| `autorizacion_crediticia` | 14.094 | 0 | 0 | 0 | 14.094 | 0 |
| `bonificacion` | 1.439 | 0 | 0 | 0 | 1.439 | 0 |
| `carga` | 14.345 | 0 | 0 | 0 | 14.345 | 0 |
| `carga_detalle` | 1.097.933 | 0 | 0 | 0 | 1.097.933 | 0 |
| `chofer` | 16 | 0 | 0 | 0 | 16 | 0 |
| `cliente` | 4.318 | 3 | 85 | 0 | 4.230 | 0 |
| `cliente_dia_visita` | 6.228 | 0 | 0 | 0 | 6.228 | 0 |
| `cobranza` | 226.285 | 0 | 452 | 0 | 225.833 | 0 |
| `comision` | 706 | 0 | 0 | 0 | 706 | 0 |
| `compra` | 5.173 | 0 | 0 | 0 | 5.173 | 0 |
| `compra_detalle` | 125.047 | 0 | 0 | 0 | 125.047 | 0 |
| `comprobante` | 288.941 | 0 | 289 | 0 | 288.652 | 0 |
| `configuracion_crediticia` | 623 | 0 | 0 | 0 | 623 | 0 |
| `deposito` | 2 | 0 | 0 | 0 | 2 | 0 |
| `descarga` | 14.297 | 0 | 0 | 0 | 14.297 | 0 |
| `descarga_detalle` | 99.315 | 0 | 0 | 0 | 99.315 | 0 |
| `devolucion` | 43.515 | 0 | 0 | 0 | 43.515 | 0 |
| `familia_producto` | 33 | 0 | 4 | 0 | 29 | 0 |
| `gasto` | 12.166 | 0 | 0 | 0 | 12.166 | 0 |
| `imputacion_cobranza` | 226.285 | 565 | 0 | 0 | 225.720 | 0 |
| `liquidacion` | 14.297 | 0 | 0 | 0 | 14.297 | 0 |
| `liquidacion_detalle` | 73.255 | 0 | 0 | 0 | 73.255 | 0 |
| `lista_precios` | 8 | 0 | 0 | 0 | 8 | 0 |
| `marca` | 114 | 0 | 4 | 0 | 110 | 0 |
| `medio_pago` | 5 | 0 | 0 | 0 | 5 | 0 |
| `motivo_no_compra` | 9 | 0 | 0 | 0 | 9 | 0 |
| `movimiento_stock` | 1.339.656 | 0 | 0 | 0 | 1.339.656 | 0 |
| `pago_proveedor` | 5.801 | 0 | 0 | 0 | 5.801 | 0 |
| `pedido` | 243.860 | 35 | 244 | 0 | 243.581 | 0 |
| `pedido_detalle` | 1.521.419 | 2.205 | 9.054 | 0 | 1.510.160 | 0 |
| `precio_producto` | 138.488 | 0 | 0 | 0 | 138.488 | 0 |
| `producto` | 996 | 0 | 6 | 1 | 991 | 0 |
| `proveedor` | 26 | 0 | 0 | 0 | 26 | 0 |
| `rechazo` | 44.133 | 0 | 0 | 0 | 44.133 | 0 |
| `registro_gps` | 351.226 | 1.754 | 1.048 | 0 | 348.424 | 0 |
| `remito_detalle` | 121.973 | 0 | 0 | 0 | 121.973 | 0 |
| `remito_ingreso` | 5.137 | 0 | 0 | 0 | 5.137 | 0 |
| `reparto` | 7.676 | 0 | 0 | 0 | 7.676 | 0 |
| `rol` | 7 | 0 | 0 | 0 | 7 | 0 |
| `rol_permiso` | 21 | 0 | 0 | 0 | 21 | 0 |
| `stock` | 1.980 | 0 | 0 | 0 | 1.980 | 0 |
| `sucursal` | 2 | 0 | 0 | 0 | 2 | 0 |
| `usuario` | 14 | 0 | 0 | 0 | 14 | 0 |
| `vendedor` | 33 | 0 | 0 | 0 | 33 | 0 |
| `visita` | 438.950 | 117 | 0 | 0 | 438.833 | 0 |
| `zona` | 30 | 0 | 0 | 0 | 30 | 0 |
| **Total (47 tablas)** | **6.527.144** | **4.681** | **11.186** | **1** | **6.511.278** | **0** |

### Desglose de `auditoria.descartes` por tabla y motivo

| Tabla | Motivo | Filas |
| --- | --- | ---: |
| `autorizacion_bonificacion` | su renglón se descartó o no existe | 2 |
| `cliente` | cliente de prueba | 3 |
| `imputacion_cobranza` | duplicado tras remapear cobranza/comprobante | 452 |
| `imputacion_cobranza` | comprobante_id huerfano | 113 |
| `pedido` | pedido de prueba | 35 |
| `pedido_detalle` | su pedido se descartó (prueba, copia u otro) | 1.728 |
| `pedido_detalle` | renglón anulado (par positivo y negativo) | 384 |
| `pedido_detalle` | valores irrecuperables | 83 |
| `pedido_detalle` | pedido inexistente | 10 |
| `registro_gps` | coordenadas en (0, 0) sin señal | 1.754 |
| `visita` | cliente inexistente, sin forma de recuperarlo | 117 |

### Desglose de `auditoria.mapa_duplicados` por entidad

| Entidad | Copias mapeadas al ID canónico |
| --- | ---: |
| `cliente` | 85 |
| `cobranza` | 452 |
| `comprobante` | 289 |
| `familia_producto` | 4 |
| `marca` | 4 |
| `pedido` | 244 |
| `pedido_detalle` | 9.054 |
| `producto` | 6 |
| `registro_gps` | 1.048 |

## 3. Conciliación de venta neta mensual (`sucio` vs `limpio`)

En `sucio`, la venta convertible suma todos los `pedido_detalle.subtotal` cuyo texto contiene un número legible (antes de eliminar los ~9.047 renglones duplicados de `pedido_detalle`, los 244 pedidos duplicados, los 35 pedidos de prueba `T…`, los 761 renglones huérfanos y los 381 anulados). Por su parte, `limpio` descuenta toda esa inflación artificial e incorpora los ~3.800 renglones cuyo `subtotal` venía como texto basura (`N/A`, `NULL`, `-`, `s/d`) y fue reconstruido con `cantidad × precio_unitario × (1 − bonificación/100)` y las 101 cabeceras cuyo año corrupto (`2014`, `2052`, `2205`, `2502`) volvió a su mes real.

| Período | Pedidos (`limpio`) | Renglones (`sucio`) | Subtotales ilegibles (`sucio`) | Renglones (`limpio`) | Venta `sucio` convertible ($) | Venta `limpio` ($) | Diferencia ($) | Dif (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `2024-01` | 10.615 | 64.467 | 166 | 64.093 | 713.496.487,99 | 710.809.223,64 | -2.687.264,35 | -0.38 % |
| `2024-02` | 10.095 | 61.403 | 131 | 60.643 | 808.934.508,66 | 805.733.402,42 | -3.201.106,24 | -0.40 % |
| `2024-03` | 10.123 | 60.361 | 163 | 60.029 | 810.733.976,02 | 807.867.481,43 | -2.866.494,59 | -0.35 % |
| `2024-04` | 9.532 | 54.270 | 145 | 53.860 | 800.298.044,26 | 795.851.793,21 | -4.446.251,05 | -0.56 % |
| `2024-05` | 9.588 | 52.340 | 127 | 52.065 | 718.696.082,31 | 716.578.286,99 | -2.117.795,32 | -0.29 % |
| `2024-06` | 8.285 | 45.328 | 129 | 45.040 | 626.249.490,61 | 623.779.857,06 | -2.469.633,55 | -0.39 % |
| `2024-07` | 9.400 | 52.721 | 124 | 52.385 | 837.417.587,56 | 834.430.076,95 | -2.987.510,61 | -0.36 % |
| `2024-08` | 9.879 | 55.159 | 129 | 54.842 | 919.951.336,12 | 916.208.859,68 | -3.742.476,44 | -0.41 % |
| `2024-09` | 9.759 | 55.057 | 133 | 54.686 | 903.837.100,91 | 899.065.207,78 | -4.771.893,13 | -0.53 % |
| `2024-10` | 10.900 | 65.604 | 158 | 65.223 | 1.168.233.428,04 | 1.164.322.911,28 | -3.910.516,76 | -0.33 % |
| `2024-11` | 10.493 | 66.915 | 148 | 66.474 | 1.254.089.267,89 | 1.247.836.151,16 | -6.253.116,73 | -0.50 % |
| `2024-12` | 9.607 | 66.173 | 174 | 65.775 | 1.503.760.562,94 | 1.498.100.152,70 | -5.660.410,24 | -0.38 % |
| `2025-01` | 10.174 | 68.799 | 162 | 68.412 | 1.445.643.121,06 | 1.440.081.191,64 | -5.561.929,42 | -0.38 % |
| `2025-02` | 9.329 | 62.967 | 160 | 62.602 | 1.363.988.912,71 | 1.359.574.451,52 | -4.414.461,19 | -0.32 % |
| `2025-03` | 8.812 | 57.957 | 136 | 57.672 | 1.362.942.319,71 | 1.358.674.929,53 | -4.267.390,18 | -0.31 % |
| `2025-04` | 9.586 | 61.590 | 132 | 61.211 | 1.290.426.087,03 | 1.286.158.371,28 | -4.267.715,75 | -0.33 % |
| `2025-05` | 10.973 | 68.131 | 166 | 67.721 | 1.364.424.330,74 | 1.359.665.946,02 | -4.758.384,72 | -0.35 % |
| `2025-06` | 10.224 | 63.097 | 176 | 62.720 | 1.286.569.748,87 | 1.283.151.519,82 | -3.418.229,05 | -0.27 % |
| `2025-07` | 10.967 | 68.817 | 185 | 68.364 | 1.634.204.418,59 | 1.626.103.705,79 | -8.100.712,80 | -0.50 % |
| `2025-08` | 10.515 | 66.360 | 181 | 65.966 | 1.812.590.534,10 | 1.809.072.581,61 | -3.517.952,49 | -0.19 % |
| `2025-09` | 11.384 | 72.894 | 166 | 72.436 | 1.796.263.068,33 | 1.787.825.194,78 | -8.437.873,55 | -0.47 % |
| `2025-10` | 11.782 | 78.474 | 195 | 77.941 | 2.091.605.567,55 | 2.082.851.555,88 | -8.754.011,67 | -0.42 % |
| `2025-11` | 10.223 | 69.306 | 158 | 68.882 | 1.888.266.241,01 | 1.884.018.821,59 | -4.247.419,42 | -0.22 % |
| `2025-12` | 11.334 | 81.574 | 198 | 81.115 | 2.305.161.573,27 | 2.298.472.122,06 | -6.689.451,21 | -0.29 % |
| `fecha_corrupta_o_fuera_rango` | 1 | 700 | 3 | 3 | 12.384.247,25 | 25.051,85 | -12.359.195,40 | -99.80 % |
| `pedido_huerfano` | 0 | 761 | 3 | 0 | 16.188.321,00 | 0,00 | -16.188.321,00 | -100.00 % |
| `prueba_T` | 0 | 194 | 0 | 0 | 4.445.659,43 | 0,00 | -4.445.659,43 | -100.00 % |
| **Total** | **243.580** | **1.521.419** | **3.748** | **1.510.160** | **30.740.802.023,96** | **30.596.258.847,67** | **-144.543.176,29** | **-0.47 %** |

### Nulos legítimos conservados en columnas opcionales de `limpio`

| Tabla | Columna | Filas con `NULL` | Criterio aplicado |
| --- | --- | ---: | --- |
| `cliente` | `direccion` | 42 | Opcional no relevado en origen (no se inventan calles) |
| `cliente` | `lista_precios_id` | 42 | Opcional sin lista asignada en padrón |
| `cliente` | `cuit` | 2.080 | Consumidores finales sin CUIT o CUIT truncado (<11 dígitos) anulado |
| `cliente` | `latitud / longitud` | 42 | Sin georreferenciación o punto (0, 0) anulado |
| `visita` | `latitud / longitud` | 4.389 | Visitas registradas con GPS apagado / sin señal en dispositivo |
| `liquidacion` | `usuario_id` | 43 | Liquidaciones cerradas sin cajero/usuario registrado en origen |
| `reparto` | `vehiculo` | 560 | Retiros de cliente en mostrador/depósito (sin camión asignado) |

## 4. Revisión humana: muestras lado a lado (`sucio` vs `limpio`)

### 4.1 Muestra de 20 clientes (12 con reparaciones + 8 originalmente sanos)

| `id` | Razón social (`sucio` → `limpio`) | Condición fiscal (`sucio` → `limpio`) | CUIT (`sucio` → `limpio`) | Coordenadas (`sucio` → `limpio`) |
| ---: | --- | --- | --- | --- |
| 1 | CARLOS LOTTERO → **CARLOS LOTTERO** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 23-43756662-3 → **23-43756662-3** | -27.476345,-58.820594 → **-27.476345,-58.820594** |
| 2 | CONSUMO INTERNO → **CONSUMO INTERNO** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.467476,-58.801505 → **-27.467476,-58.801505** |
| 3 | RAMIREZ DAMIAN ANGEL → **RAMIREZ DAMIAN ANGEL** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.516008,-58.799872 → **-27.516008,-58.799872** |
| 4 | CANTERO JORGE ROLANDO → **CANTERO JORGE ROLANDO** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 27118087157 → **27-11808715-7** | -27.490712,-58.785976 → **-27.490712,-58.785976** |
| 5 | ROLDAN ALONSO ANDRES ALEJ… → **ROLDAN ALONSO ANDRES ALEJ…** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.490093,-58.793037 → **-27.490093,-58.793037** |
| 6 | ROLDAN ALONSO FEDERICO SE… → **ROLDAN ALONSO FEDERICO SE…** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 27-24739433-3 → **27-24739433-3** | -27.486339,-58.789195 → **-27.486339,-58.789195** |
| 7 | MELGAREJO GOMEZ ENZO MANU… → **MELGAREJO GOMEZ ENZO MANU…** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.484535,-58.796905 → **-27.484535,-58.796905** |
| 8 | MOYANO EMANUEL → **MOYANO EMANUEL** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 27-18093918-6 → **27-18093918-6** | -27.482801,-58.826135 → **-27.482801,-58.826135** |
| 9 | BARRIOS JUAN → **BARRIOS JUAN** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.481532,-58.816296 → **-27.481532,-58.816296** |
| 12 | MACHUCA HUGO RITO → **MACHUCA HUGO RITO** | RESP. MONOTRIBUTO → **RESP. MONOTRIBUTO** | 23342637264 → **23-34263726-4** | -27.480150,-58.842809 → **-27.480150,-58.842809** |
| 22 | LOPEZ LUIS SAUL → **LOPEZ LUIS SAUL** | CF → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.496246,-58.823743 → **-27.496246,-58.823743** |
| 31 | PANADERIA SAN EXPEDITO II → **PANADERIA SAN EXPEDITO II** | CF → **CONSUMIDOR FINAL** | 20-35861671-3 → **20-35861671-3** | -27.487864,-58.814973 → **-27.487864,-58.814973** |
| 33 | VALENZUELA BRUNO HERNÁN → **VALENZUELA BRUNO HERNÁN** | Consumidor Final → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.464962,-58.833864 → **-27.464962,-58.833864** |
| 37 | Aguirre Adrian → **AGUIRRE ADRIAN** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.446624,-58.857627 → **-27.446624,-58.857627** |
| 39 | ZACARÍAS RAMIREZ → **ZACARÍAS RAMIREZ** | RESP. MONOTRIBUTO → **RESP. MONOTRIBUTO** | 27394427239 → **27-39442723-9** | -27.459445,-58.821828 → **-27.459445,-58.821828** |
| 42 | LEZCANO GUSTAVO → **LEZCANO GUSTAVO** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 27184787186 → **27-18478718-6** | -27.474953,-58.825395 → **-27.474953,-58.825395** |
| 44 | ESTUP VERÓNICA → **ESTUP VERÓNICA** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 23279749693 → **23-27974969-3** | -27.431200,-58.827151 → **-27.431200,-58.827151** |
| 53 | POLLERÍA DOÃ‘A ISABEL → **POLLERÍA DOÑA ISABEL** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.442676,-58.829109 → **-27.442676,-58.829109** |
| 60 | ARZUAGA SANDRA → **ARZUAGA SANDRA** | CONSUMIDOR FINAL → **CONSUMIDOR FINAL** | 20322963530 → **20-32296353-0** | -27.440257,-58.816889 → **-27.440257,-58.816889** |
| 61 | AUTOSERVICIO LA LUZ → **AUTOSERVICIO LA LUZ** | CF → **CONSUMIDOR FINAL** | `NULL` → **`NULL`** | -27.497248,-58.824369 → **-27.497248,-58.824369** |

### 4.2 Muestra de 20 pedidos (12 con reparaciones + 8 originalmente sanos)

| `id` | Cliente (`sucio` → `limpio`) | Fecha/hora (`sucio` → `limpio`) | Entrega (`sucio` → `limpio`) | Neto cabecera (`sucio` → `limpio`) | Suma detalle (`limpio`) |
| ---: | --- | --- | --- | --- | ---: |
| 1 | 1207 → **1207** | 2024-01-02 08:44:03 → **2024-01-02 08:44** | 2024-01-03 → **2024-01-03** | 82284.67 → **82.284,67** | 82.284,67 |
| 2 | 3 → **3** | 2024-01-02 09:01:27 → **2024-01-02 09:01** | 2024-01-03 → **2024-01-03** | 928.22 → **928,22** | 928,22 |
| 3 | 2032 → **2032** | 2024-01-02 09:25:27 → **2024-01-02 09:25** | 2024-01-03 → **2024-01-03** | 4145.59 → **4.145,59** | 4.145,59 |
| 4 | 1274 → **1274** | 2024-01-02 09:48:10 → **2024-01-02 09:48** | 2024-01-03 → **2024-01-03** | 123118.92 → **123.118,92** | 123.118,92 |
| 5 | 2077 → **2077** | 2024-01-02 08:39:49 → **2024-01-02 08:39** | 2024-01-03 → **2024-01-03** | 22922.16 → **22.922,16** | 22.922,16 |
| 6 | 1803 → **1803** | 2024-01-02 09:14:58 → **2024-01-02 09:14** | 2024-01-03 → **2024-01-03** | 7705.35 → **7.705,35** | 7.705,35 |
| 7 | 423 → **423** | 2024-01-02 09:26:38 → **2024-01-02 09:26** | 2024-01-03 → **2024-01-03** | 22286.09 → **22.286,09** | 22.286,09 |
| 8 | 393 → **393** | 2024-01-02 09:42:34 → **2024-01-02 09:42** | 2024-01-03 → **2024-01-03** | 48144.95 → **48.144,95** | 48.144,95 |
| 45 | 988 → **988** | 2024-01-02 12:41:59 → **2024-01-02 12:41** | 2024-01-03 → **2024-01-03** | 75.996,62 → **75.996,62** | 75.996,62 |
| 65 | 35 → **35** | 2024-01-02 10:38:37 → **2024-01-02 10:38** | 2024-01-03 → **2024-01-03** |  → **63.869,37** | 63.869,37 |
| 67 | 341 → **341** | 02/01/2024 11:07 → **2024-01-02 11:07** | 2024-01-03 → **2024-01-03** | 51154.65 → **51.154,65** | 51.154,65 |
| 75 | 58 → **58** | 02/01/2024 15:55 → **2024-01-02 15:55** | 2024-01-03 → **2024-01-03** | 7876.15 → **7.876,15** | 7.876,15 |
| 77 | 4257 → **1280** | 2024-01-02 16:26:01 → **2024-01-02 16:26** | 2024-01-03 → **2024-01-03** | 74677.28 → **74.677,28** | 74.677,28 |
| 83 | 355 → **355** | 2024-01-02 18:09:20 → **2024-01-02 18:09** | 2024-01-03 → **2024-01-03** | 3268,87 → **3.268,87** | 3.268,87 |
| 90 | 967 → **967** | 2024-01-02 09:45:46 → **2024-01-02 09:45** | 2024-01-03 → **2024-01-03** | 486004,76 → **486.004,76** | 486.004,76 |
| 137 | 517 → **517** | 2024-01-02 09:19:07 → **2024-01-02 09:19** | 2024-01-03 → **2024-01-03** |  → **24.662,52** | 24.662,52 |
| 139 | 4263 → **1604** | 2024-01-02 09:59:12 → **2024-01-02 09:59** | 2024-01-03 → **2024-01-03** | 20071.27 → **20.071,27** | 20.071,27 |
| 141 | 1813 → **1813** | 02/01/2024 10:40 → **2024-01-02 10:40** | 2024-01-03 → **2024-01-03** | 22690.68 → **22.690,68** | 22.690,68 |
| 149 | 544 → **544** | 2024-01-02 13:02:56 → **2024-01-02 13:02** | 2024-01-03 → **2024-01-03** | 6949,51 → **6.949,51** | 6.949,51 |
| 150 | 1893 → **1893** | 2024-01-02 13:20:16 → **2024-01-02 13:20** | 2024-01-03 → **2024-01-03** | 50000,42 → **50.000,42** | 50.000,42 |

### 4.3 Muestra de 10 liquidaciones (`original = rechazos + devoluciones + cta_cte + gastos + cobrado − diferencia`)

| `id` | Fecha | Original (`sucio` → `limpio`) | Rechazos | Devoluciones | Cta. Cte. | Gastos | Cobrado | Diferencia |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 14297 | 2025-12-31 | 2.514.676,45 → **2.514.676,45** | 120.124,26 | 87.186,60 | 771.889,84 | 89.552,82 | 1.445.922,93 | 0,00 |
| 8674 | 2025-03-20 | 1.618.968,14 → **1.618.968,14** | 60.413,67 | 124.543,52 | 92.773,67 | 69.970,71 | 1.271.266,57 | 0,00 |
| 3051 | 2024-06-07 | 509.141,56 → **509.141,56** | 0,00 | 14.703,92 | 6.784,16 | 0,00 | 487.653,48 | 0,00 |
| 11725 | 2025-08-26 | 1.177.045,75 → **1.177.045,75** | 0,00 | 0,00 | 1.003.843,51 | 0,00 | 173.202,24 | 0,00 |
| 6102 | 2024-11-09 | 3.194.730,46 → **3.194.730,46** | 132.928,44 | 133.387,87 | 124.581,93 | 75.037,90 | 2.728.794,32 | 0,00 |
| 479 | 2024-01-26 | 583.117,42 → **583.117,42** | 0,00 | 0,00 | 173.844,42 | 0,00 | 409.273,00 | 0,00 |
| 9153 | 2025-04-16 | 1.814.550,43 → **1.814.550,43** | 36.929,19 | 71.265,91 | 252.149,51 | 81.074,43 | 1.373.131,39 | 0,00 |
| 3530 | 2024-07-04 | 644.114,96 → **644.114,96** | 0,00 | 25.776,83 | 50.393,09 | 58.017,65 | 509.927,39 | 0,00 |
| 12204 | 2025-09-18 | 2.416.624,37 → **2.416.624,37** | 71.329,95 | 80.335,57 | 1.061.525,66 | 139.381,61 | 1.064.051,58 | 0,00 |
| 6581 | 2024-12-04 | 96.346,61 → **96.346,61** | 0,00 | 0,00 | 0,00 | 0,00 | 96.346,61 | 0,00 |
