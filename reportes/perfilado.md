# Perfilado del schema `sucio`

Generado el 2026-12-11 23:32 con `src/perfilado.py` (136 segundos).

Cómo leerlo: la primera parte compara los datos con las reglas de `limpio` (`sql/transaccional/ddl_limpio.sql`) y lista lo que no las cumple. La segunda tiene una ficha por tabla: un renglón por columna y, debajo, los valores de las columnas con pocos valores distintos y las "formas" del texto (cada dígito pasa a 9 y cada letra a A). Lo que no aparece como hallazgo igual puede estar mal: los duplicados escritos distinto, los valores fuera de escala y los formatos mezclados se ven en las fichas.

## Resumen

| Tabla | Filas | Columnas | Reglas de limpio que no se cumplen |
| --- | ---: | ---: | ---: |
| [`sucursal`](#sucursal--2-filas) | 2 | 3 |  |
| [`zona`](#zona--30-filas) | 30 | 5 |  |
| [`vendedor`](#vendedor--33-filas) | 33 | 6 |  |
| [`chofer`](#chofer--16-filas) | 16 | 4 |  |
| [`lista_precios`](#lista_precios--8-filas) | 8 | 4 |  |
| [`cliente`](#cliente--4318-filas) | 4.318 | 18 | 2 |
| [`cliente_dia_visita`](#cliente_dia_visita--6228-filas) | 6.228 | 2 |  |
| [`proveedor`](#proveedor--26-filas) | 26 | 6 |  |
| [`familia_producto`](#familia_producto--33-filas) | 33 | 2 | 1 |
| [`marca`](#marca--114-filas) | 114 | 2 | 1 |
| [`producto`](#producto--996-filas) | 996 | 11 | 3 |
| [`precio_producto`](#precio_producto--138488-filas) | 138.488 | 7 |  |
| [`rol`](#rol--7-filas) | 7 | 2 |  |
| [`rol_permiso`](#rol_permiso--21-filas) | 21 | 2 |  |
| [`usuario`](#usuario--14-filas) | 14 | 5 |  |
| [`deposito`](#deposito--2-filas) | 2 | 4 |  |
| [`medio_pago`](#medio_pago--5-filas) | 5 | 2 |  |
| [`motivo_no_compra`](#motivo_no_compra--9-filas) | 9 | 2 |  |
| [`reparto`](#reparto--7676-filas) | 7.676 | 5 |  |
| [`carga`](#carga--14345-filas) | 14.345 | 9 |  |
| [`visita`](#visita--438950-filas) | 438.950 | 9 | 2 |
| [`registro_gps`](#registro_gps--351226-filas) | 351.226 | 5 |  |
| [`bonificacion`](#bonificacion--1439-filas) | 1.439 | 7 |  |
| [`pedido`](#pedido--243860-filas) | 243.860 | 17 | 6 |
| [`pedido_detalle`](#pedido_detalle--1521419-filas) | 1.521.419 | 10 | 3 |
| [`autorizacion_bonificacion`](#autorizacion_bonificacion--37267-filas) | 37.267 | 8 |  |
| [`configuracion_crediticia`](#configuracion_crediticia--623-filas) | 623 | 4 |  |
| [`autorizacion_crediticia`](#autorizacion_crediticia--14094-filas) | 14.094 | 9 |  |
| [`comision`](#comision--706-filas) | 706 | 7 |  |
| [`carga_detalle`](#carga_detalle--1097933-filas) | 1.097.933 | 4 |  |
| [`descarga`](#descarga--14297-filas) | 14.297 | 5 |  |
| [`descarga_detalle`](#descarga_detalle--99315-filas) | 99.315 | 4 |  |
| [`stock`](#stock--1980-filas) | 1.980 | 4 |  |
| [`compra`](#compra--5173-filas) | 5.173 | 5 |  |
| [`compra_detalle`](#compra_detalle--125047-filas) | 125.047 | 5 |  |
| [`remito_ingreso`](#remito_ingreso--5137-filas) | 5.137 | 6 |  |
| [`remito_detalle`](#remito_detalle--121973-filas) | 121.973 | 4 |  |
| [`movimiento_stock`](#movimiento_stock--1339656-filas) | 1.339.656 | 10 | 1 |
| [`comprobante`](#comprobante--288941-filas) | 288.941 | 11 | 2 |
| [`rechazo`](#rechazo--44133-filas) | 44.133 | 8 |  |
| [`devolucion`](#devolucion--43515-filas) | 43.515 | 8 |  |
| [`liquidacion`](#liquidacion--14297-filas) | 14.297 | 14 |  |
| [`liquidacion_detalle`](#liquidacion_detalle--73255-filas) | 73.255 | 6 |  |
| [`gasto`](#gasto--12166-filas) | 12.166 | 4 |  |
| [`cobranza`](#cobranza--226285-filas) | 226.285 | 7 |  |
| [`imputacion_cobranza`](#imputacion_cobranza--226285-filas) | 226.285 | 3 | 1 |
| [`pago_proveedor`](#pago_proveedor--5801-filas) | 5.801 | 6 |  |

## Hallazgos contra las reglas de `limpio`

Filas de `sucio` que hoy no entrarían en `limpio`, o que el plan pide revisar. Cada una tiene que terminar en una decisión de `docs/decisiones_limpieza.md`.

| Tabla | Columnas | Regla | Filas que no cumplen |
| --- | --- | --- | ---: |
| `cliente` | `condicion_venta` | no cumple `CHECK (((condicion_venta)::text = ANY ((ARRAY['contado'::character varying, 'cuenta_corriente'::character varying])::text[])))` | 127 |
| `cliente` | `razon_social, direccion` | posibles duplicados: mismo valor al normalizar (revisar a mano) | 84 |
| `familia_producto` | `descripcion` | repetidos al normalizar mayúsculas, espacios y acentos | 1 |
| `marca` | `descripcion` | repetidos al normalizar mayúsculas, espacios y acentos | 1 |
| `producto` | `peso_kg` | no cumple `CHECK ((peso_kg >= (0)::numeric))` | 10 |
| `producto` | `unidades_por_bulto` | no cumple `CHECK ((unidades_por_bulto > 0))` | 4 |
| `producto` | `descripcion` | posibles duplicados: mismo valor al normalizar (revisar a mano) | 6 |
| `visita` | `duracion_seg` | no cumple `CHECK ((duracion_seg >= 0))` | 878 |
| `visita` | `cliente_id` | huérfanos: apunta a un `cliente` que no existe | 219 |
| `pedido` | `vendedor_id` | obligatoria (NOT NULL) y tiene nulos | 732 |
| `pedido` | `condicion_venta` | no cumple `CHECK (((condicion_venta)::text = ANY ((ARRAY['contado'::character varying, 'cuenta_corriente'::character varying])::text[])))` | 125.450 |
| `pedido` | `estado` | no cumple `CHECK (((estado)::text = ANY ((ARRAY['pendiente'::character varying, 'autorizacion'::character varying, 'aprobado'::character varying, 'en_carga'::character varying, 'entregado'::character varying, 'rechazado'::character varying, 'cancelado'::character varying])::text[])))` | 2.439 |
| `pedido` | `origen` | no cumple `CHECK (((origen)::text = ANY ((ARRAY['vendo'::character varying, 'whatsapp'::character varying, 'telefono'::character varying, 'oficina'::character varying])::text[])))` | 3.251 |
| `pedido` | `cliente_id` | huérfanos: apunta a un `cliente` que no existe | 244 |
| `pedido` | `numero` | único (UNIQUE) y tiene repetidos | 244 |
| `pedido_detalle` | `unidad_medida` | no cumple `CHECK (((unidad_medida)::text = ANY ((ARRAY['unidad'::character varying, 'bulto'::character varying, 'pallet'::character varying])::text[])))` | 30.428 |
| `pedido_detalle` | `pedido_id` | huérfanos: apunta a un `pedido` que no existe | 761 |
| `pedido_detalle` | `producto_id` | huérfanos: apunta a un `producto` que no existe | 1.521 |
| `movimiento_stock` | `tipo` | no cumple `CHECK (((tipo)::text = ANY ((ARRAY['ingreso_compra'::character varying, 'carga'::character varying, 'descarga'::character varying, 'devolucion'::character varying, 'ajuste'::character varying, 'transferencia'::character varying])::text[])))` | 13.397 |
| `comprobante` | `tipo` | no cumple `CHECK (((tipo)::text = ANY ((ARRAY['FC'::character varying, 'NC'::character varying, 'ND'::character varying])::text[])))` | 2.889 |
| `comprobante` | `tipo, letra, punto_venta, numero` | único (UNIQUE) y tiene repetidos | 286 |
| `imputacion_cobranza` | `comprobante_id` | huérfanos: apunta a un `comprobante` que no existe | 113 |

### Reglas que no se pueden controlar sobre `sucio`

Casi siempre es porque la columna es texto en `sucio` y la regla compara números o fechas. Se controlan después de convertir la columna, al cargar en `limpio`.

| Tabla | Regla | Motivo |
| --- | --- | --- |
| `pedido_detalle` | `CHECK ((cantidad > (0)::numeric))` | operator does not exist: text > numeric |
| `pedido_detalle` | `CHECK (((porcentaje_bonificacion >= (0)::numeric) AND (porcentaje_bonificacion <= (100)::numeric)))` | operator does not exist: text >= numeric |
| `comprobante` | `CHECK ((importe_total >= (0)::numeric))` | operator does not exist: text >= numeric |
| `cobranza` | `CHECK ((importe > (0)::numeric))` | operator does not exist: text > numeric |

## Fichas por tabla

### `sucursal` — 2 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 2 |  |  |  |
| `nombre` | character varying | character varying | sí | 0 | 0 | 2 |  |  |  |
| `localidad` | character varying | character varying |  | 0 | 0 | 2 |  |  |  |

**`nombre`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| DISTRIBUDATA CORRIENTES | 1 |
| DISTRIBUDATA RESISTENCIA | 1 |

**`localidad`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CORRIENTES | 1 |
| RESISTENCIA | 1 |

### `zona` — 30 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 30 |  |  |  |
| `codigo` | character varying | character varying |  | 0 | 0 | 30 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 30 |  |  |  |
| `localidad` | character varying | character varying |  | 0 | 0 | 3 |  |  |  |
| `sucursal_id` | integer | integer |  | 0 |  | 2 |  |  |  |

**`codigo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| C01 | 1 |
| C02 | 1 |
| C03 | 1 |
| C04 | 1 |
| C05 | 1 |
| C06 | 1 |
| C07 | 1 |
| C08 | 1 |
| C09 | 1 |
| C10 | 1 |
| C11 | 1 |
| C12 | 1 |
| C13 | 1 |
| C14 | 1 |
| C15 | 1 |
| C16 | 1 |
| C17 | 1 |
| R01 | 1 |
| R02 | 1 |
| R03 | 1 |
| R04 | 1 |
| R05 | 1 |
| R06 | 1 |
| R07 | 1 |
| R08 | 1 |
| R09 | 1 |
| R10 | 1 |
| R11 | 1 |
| R12 | 1 |
| R13 | 1 |

**`descripcion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CTES - BERON DE ASTRADA | 1 |
| CTES - CAMBA CUA | 1 |
| CTES - CENTRO | 1 |
| CTES - COSTANERA | 1 |
| CTES - DOCTOR MONTAÑA | 1 |
| CTES - INDUSTRIAL | 1 |
| CTES - LAGUNA BRAVA | 1 |
| CTES - LAGUNA SECA | 1 |
| CTES - LA ROSADA | 1 |
| CTES - MOLINA PUNTA | 1 |
| CTES - PASO DE LA PATRIA - RIACHUELO | 1 |
| CTES - PATONO | 1 |
| CTES - PIRAYUI | 1 |
| CTES - QUILMES | 1 |
| CTES - SAN BENITO | 1 |
| CTES - SAN GERONIMO | 1 |
| CTES - SANTA ROSA | 1 |
| RCIA - BARRANQUERAS | 1 |
| RCIA - BARRIO TOBA | 1 |
| RCIA - CENTRO | 1 |
| RCIA - GOLF CLUB | 1 |
| RCIA - LA ROTONDA | 1 |
| RCIA - SANTA INES | 1 |
| RCIA - VILLA ALVEAR | 1 |
| RCIA - VILLA DON ALBERTO | 1 |
| RCIA - VILLA LUZURIAGA | 1 |
| RCIA - VILLA ODORICO | 1 |
| RCIA - VILLA PRIMERO | 1 |
| RCIA - VILLA RIO NEGRO | 1 |
| RCIA - VILLA SAN MARTIN | 1 |

**`localidad`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CORRIENTES | 17 |
| RESISTENCIA | 12 |
| BARRANQUERAS | 1 |

### `vendedor` — 33 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 33 |  |  |  |
| `codigo` | character varying | character varying | sí | 0 | 0 | 33 |  |  |  |
| `nombre` | character varying | character varying | sí | 0 | 0 | 33 |  |  |  |
| `zona_id` | integer | integer |  | 0 |  | 30 |  |  |  |
| `porcentaje_comision` | numeric | numeric |  | 0 |  | 5 | 0,00 | 3,00 | 2,08 |
| `activo` | boolean | boolean | sí | 0 |  | 2 |  |  |  |

**`codigo`: formas del texto** — 1 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `999` | 33 | 101 | 1 | 33 |

**`nombre`**: texto libre, 18 formas distintas.

**`activo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| true | 32 |
| false | 1 |

### `chofer` — 16 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 16 |  |  |  |
| `codigo` | character varying | character varying | sí | 0 | 0 | 16 |  |  |  |
| `nombre` | character varying | character varying | sí | 0 | 0 | 16 |  |  |  |
| `activo` | boolean | boolean | sí | 0 |  | 2 |  |  |  |

**`codigo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CH501 | 1 |
| CH502 | 1 |
| CH503 | 1 |
| CH504 | 1 |
| CH505 | 1 |
| CH506 | 1 |
| CH507 | 1 |
| CH508 | 1 |
| CH509 | 1 |
| CH510 | 1 |
| CH511 | 1 |
| CH512 | 1 |
| CH513 | 1 |
| CH514 | 1 |
| CH515 | 1 |
| CH516 | 1 |

**`nombre`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| ALEGRE CRISTIAN | 1 |
| AYALA ALBERTO | 1 |
| ESQUIVEL MARCELO | 1 |
| GONZALEZ EZEQUIEL | 1 |
| GONZALEZ JORGE | 1 |
| MEDINA MAXIMILIANO | 1 |
| OVIEDO JUAN | 1 |
| OVIEDO OSCAR | 1 |
| PEREZ SERGIO | 1 |
| QUIROGA RICARDO | 1 |
| RIOS PABLO | 1 |
| ROMERO ANIBAL | 1 |
| SILVA OSCAR | 1 |
| SOSA JOSE | 1 |
| VALDEZ ALBERTO | 1 |
| VILLALBA RAMON | 1 |

**`activo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| true | 15 |
| false | 1 |

### `lista_precios` — 8 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 8 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 8 |  |  |  |
| `vigencia_desde` | date | date |  | 0 |  | 1 | 2020-01-01 | 2020-01-01 |  |
| `vigencia_hasta` | date | date |  | 8 (100,0 %) |  | 0 |  |  |  |

**`descripcion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| AGRUPACION 16 | 1 |
| AGRUPACION 26 | 1 |
| LISTA 11 | 1 |
| LISTA 12 | 1 |
| LISTA 13 | 1 |
| LISTA 14 | 1 |
| LISTA 15 | 1 |
| LISTA 16 | 1 |

### `cliente` — 4.318 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 4.318 |  |  |  |
| `codigo` | character varying | character varying | sí | 0 | 0 | 4.318 |  |  |  |
| `nombre` | character varying | character varying |  | 481 (11,1 %) | 0 | 1.097 |  |  |  |
| `apellido` | character varying | character varying |  | 508 (11,8 %) | 0 | 772 |  |  |  |
| `razon_social` | character varying | character varying |  | 0 | 0 | 3.883 |  |  |  |
| `nombre_comercial` | character varying | character varying |  | 881 (20,4 %) | 0 | 971 |  |  |  |
| `cuit` | character varying | character varying |  | 2.072 (48,0 %) | 0 | 2.206 |  |  |  |
| `telefono` | character varying | character varying |  | 637 (14,8 %) | 0 | 3.606 |  |  |  |
| `direccion` | character varying | character varying |  | 43 (1,0 %) | 0 | 4.154 |  |  |  |
| `latitud` | numeric | numeric |  | 2 (0,0 %) |  | 4.067 | -59,02 | 58,86 | -27,21 |
| `longitud` | numeric | numeric |  | 2 (0,0 %) |  | 4.134 | -59,05 | 0,00 | -57,93 |
| `zona_id` | integer | integer |  | 65 (1,5 %) |  | 30 |  |  |  |
| `vendedor_id` | integer | integer |  | 36 (0,8 %) |  | 32 |  |  |  |
| `lista_precios_id` | integer | integer |  | 43 (1,0 %) |  | 8 |  |  |  |
| `condicion_fiscal` | character varying | character varying |  | 1 (0,0 %) | 0 | 17 |  |  |  |
| `condicion_venta` | character varying | character varying | sí | 0 | 0 | 8 |  |  |  |
| `activo` | boolean | boolean | sí | 0 |  | 2 |  |  |  |
| `fecha_alta` | date | date |  | 0 |  | 2.552 | 2015-01-02 | 2025-12-15 |  |

**`codigo`: formas del texto** — 3 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `999999` | 4.232 | 400001 | 1 | 4.232 |
| `9999999` | 85 | 1300048 | 4.234 | 4.318 |
| `9` | 1 | 0 | 4.233 | 4.233 |

**`nombre`**: texto libre, 146 formas distintas.

**`apellido`: formas del texto** — 15 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `AAAAAA` | 987 | ACOSTA | 1 | 4.314 |
| `AAAAAAA` | 840 | ACEVEDO | 2 | 4.315 |
| `AAAAA` | 758 | ABBUD | 22 | 4.299 |
| `AAAAAAAA` | 467 | AGOSTINA | 19 | 4.310 |
| `AAAA` | 365 | ABEL | 14 | 4.303 |
| `AAAAAAAAA` | 220 | ALEJANDRA | 7 | 4.286 |
| `AAAAAAAAAA` | 92 | ALTAMIRANO | 24 | 4.134 |
| `AAA` | 26 | ANA | 122 | 1.745 |
| `AA` | 26 | DE | 73 | 1.993 |
| `AAAAAAAAAAAA` | 13 | AUTOSERVICIO | 61 | 1.403 |
| `AAAAAAAAAAA` | 11 | ALEJANDRINA | 243 | 1.855 |
| `AAAAAAAAAAAAAA` | 2 | HAMBURGUESERÍA | 227 | 668 |
| *(otras 3)* | | | | |

**`razon_social`**: texto libre, 619 formas distintas.

**`nombre_comercial`**: texto libre, 307 formas distintas.

**`cuit`: formas del texto** — 5 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `99-99999999-9` | 1.686 | 20-10019088-6 | 1 | 4.316 |
| `99999999999` | 336 | 20100204747 | 4 | 4.307 |
| `99.99999999.9` | 112 | 20.10405444.8 | 63 | 4.302 |
| `99 99999999 9` | 57 | 20 12040476 9 | 70 | 4.306 |
| `999999999` | 55 | 201014001 | 83 | 4.221 |

**`telefono`: formas del texto** — 6 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9999999999` | 2.579 | 1111111111 | 1 | 4.318 |
| `(9999) 9-999999` | 222 | (0362) 4-100945 | 3 | 4.278 |
| `+99 9 999 9999999` | 222 | +54 9 362 4100371 | 6 | 4.308 |
| `999-9999999` | 220 | 362-4114419 | 7 | 4.302 |
| `9999999` | 219 | 4111023 | 9 | 4.288 |
| `999999999999` | 219 | 036215118313 | 8 | 4.300 |

**`direccion`**: texto libre, 1.128 formas distintas.

**`condicion_fiscal`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CONSUMIDOR FINAL | 2.916 |
| RESP. MONOTRIBUTO | 587 |
| RESP. INSCRIPTO | 364 |
| Consumidor Final | 111 |
| CONS. FINAL | 91 |
| CF | 82 |
| NO CATEGORIZADO | 58 |
| RESP MONOTRIBUTO | 24 |
| MONOTRIBUTO | 17 |
| Monotributista | 13 |
| MT | 13 |
| R.I. | 12 |
| RESP INSCRIPTO  | 11 |
| Responsable Inscripto | 7 |
| RI | 6 |
| No categorizado | 3 |
| NC | 2 |
| *(nulo)* | 1 |

**`condicion_venta`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| contado | 3.569 |
| cuenta_corriente | 622 |
| CONTADO | 44 |
| efectivo | 35 |
| Contado | 33 |
| Cta. Cte. | 8 |
| cuenta corriente | 4 |
| CTA CTE | 3 |

**`activo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| true | 3.373 |
| false | 945 |

### `cliente_dia_visita` — 6.228 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `cliente_id` | integer | integer | sí | 0 |  | 4.230 |  |  |  |
| `dia_semana` | smallint | smallint | sí | 0 |  | 6 | 1 | 6 | 3,48 |

### `proveedor` — 26 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 26 |  |  |  |
| `codigo` | character varying | character varying | sí | 0 | 0 | 26 |  |  |  |
| `razon_social` | character varying | character varying | sí | 0 | 0 | 26 |  |  |  |
| `cuit` | character varying | character varying |  | 0 | 0 | 26 |  |  |  |
| `plazo_pago_dias` | integer | integer |  | 0 |  | 3 | 30 | 60 | 37,50 |
| `condiciones_comerciales` | text | text |  | 0 | 0 | 3 |  |  |  |

**`codigo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| 70001 | 1 |
| 70002 | 1 |
| 70003 | 1 |
| 70004 | 1 |
| 70005 | 1 |
| 70006 | 1 |
| 70009 | 1 |
| 70010 | 1 |
| 70011 | 1 |
| 70012 | 1 |
| 70013 | 1 |
| 70014 | 1 |
| 70015 | 1 |
| 70016 | 1 |
| 70017 | 1 |
| 70018 | 1 |
| 70019 | 1 |
| 70020 | 1 |
| 70021 | 1 |
| 70022 | 1 |
| 70023 | 1 |
| 70024 | 1 |
| 70025 | 1 |
| 70026 | 1 |
| 70027 | 1 |
| 70028 | 1 |

**`razon_social`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| ACEITERA GENERAL DEHEZA S.A. | 1 |
| ARCOR S.A.I.C. | 1 |
| BAGLEY ARGENTINA S.A. | 1 |
| CCU ARGENTINA S.A. | 1 |
| CLOROX ARGENTINA S.A. | 1 |
| COLGATE-PALMOLIVE ARGENTINA S.A. | 1 |
| COMPAÑIA INDUSTRIAL CERVECERA S.A. | 1 |
| COMPAÑIA INTRODUCTORA DE BUENOS AIRES S.… | 1 |
| COOPERATIVA AGRICOLA DE LA COLONIA LIEBI… | 1 |
| ESTABLECIMIENTO LAS MARIAS S.A.C.I.F.A. | 1 |
| FELFORT S.A. | 1 |
| GEORGALOS HNOS S.A.I.C.A. | 1 |
| HREÑUK S.A. | 1 |
| LA VIRGINIA S.A. | 1 |
| LEDESMA S.A.A.I. | 1 |
| MASTELLONE HNOS S.A. | 1 |
| MAXICONSUMO S.A. (MAROLIO) | 1 |
| MOLINO CAÑUELAS S.A.C.I.F.I.A. | 1 |
| MOLINOS RIO DE LA PLATA S.A. | 1 |
| MONDELEZ ARGENTINA S.A. | 1 |
| PEPSICO DE ARGENTINA S.R.L. | 1 |
| RPB S.A. | 1 |
| SANCOR COOPERATIVAS UNIDAS LTDA | 1 |
| S.C. JOHNSON & SON DE ARGENTINA S.A.I.C. | 1 |
| SOFTYS ARGENTINA S.A. | 1 |
| UNILEVER DE ARGENTINA S.A. | 1 |

**`cuit`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| 30-50059374-7 | 1 |
| 30-50061624-3 | 1 |
| 30-50079548-4 | 1 |
| 30-50085656-2 | 1 |
| 30-50085731-3 | 1 |
| 30-50090304-9 | 1 |
| 30-50100543-9 | 1 |
| 30-50101708-5 | 1 |
| 30-50104822-4 | 1 |
| 30-50109269-6 | 1 |
| 30-50116632-1 | 1 |
| 30-50125030-5 | 1 |
| 30-50156482-3 | 1 |
| 30-50262358-2 | 1 |
| 30-50279317-5 | 1 |
| 30-50340110-7 | 1 |
| 30-50358744-6 | 1 |
| 30-50402653-8 | 1 |
| 30-50518420-3 | 1 |
| 30-52714960-1 | 1 |
| 30-53720184-0 | 1 |
| 30-60542261-8 | 1 |
| 30-61740235-2 | 1 |
| 30-61987431-2 | 1 |
| 30-68731043-1 | 1 |
| 30-70814521-4 | 1 |

**`condiciones_comerciales`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| Pago a 30 dias. Pedido minimo 1 bulto po… | 15 |
| Pago a 45 dias. Pedido minimo 1 bulto po… | 9 |
| Pago a 60 dias. Pedido minimo 1 bulto po… | 2 |

### `familia_producto` — 33 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 33 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 33 |  |  |  |

**`descripcion`**: texto libre, 23 formas distintas.

### `marca` — 114 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 114 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 114 |  |  |  |

**`descripcion`**: texto libre, 35 formas distintas.

### `producto` — 996 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 996 |  |  |  |
| `codigo` | character varying | character varying | sí | 0 | 0 | 996 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 996 |  |  |  |
| `familia_id` | integer | integer |  | 10 (1,0 %) |  | 33 |  |  |  |
| `marca_id` | integer | integer |  | 0 |  | 114 |  |  |  |
| `proveedor_id` | integer | integer |  | 0 |  | 26 |  |  |  |
| `costo` | numeric | numeric |  | 0 |  | 930 | 286,43 | 122.187,49 | 3.200,37 |
| `peso_kg` | numeric | numeric |  | 0 |  | 92 | -1,21 | 6,34 | 0,65 |
| `unidades_por_bulto` | integer | integer | sí | 0 |  | 15 | 0 | 50 | 15,52 |
| `bultos_por_pallet` | integer | integer |  | 0 |  | 24 | 6 | 182 | 77,81 |
| `activo` | boolean | boolean | sí | 0 |  | 1 |  |  |  |

**`codigo`: formas del texto** — 3 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `999999` | 878 | 125832 | 113 | 990 |
| `99999` | 112 | 11083 | 1 | 112 |
| `999999-9` | 6 | 300245-1 | 991 | 996 |

**`descripcion`**: texto libre, 718 formas distintas.

**`activo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| true | 996 |

### `precio_producto` — 138.488 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 138.488 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `lista_precios_id` | integer | integer | sí | 0 |  | 8 |  |  |  |
| `precio_unitario` | numeric | numeric | sí | 0 |  | 100.661 | 124,37 | 164.149,24 | 2.910,11 |
| `precio_bulto` | numeric | numeric |  | 0 |  | 105.321 | 650,33 | 340.774,69 | 31.320,40 |
| `vigencia_desde` | date | date | sí | 0 |  | 334 | 2023-12-18 | 2025-12-29 |  |
| `vigencia_hasta` | date | date |  | 7.920 (5,7 %) |  | 322 | 2024-01-18 | 2025-12-28 |  |

### `rol` — 7 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 7 |  |  |  |
| `nombre` | character varying | character varying | sí | 0 | 0 | 7 |  |  |  |

**`nombre`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| ADMINISTRADOR | 1 |
| CREDITOS Y COBRANZAS | 1 |
| DEPOSITO | 1 |
| FACTURACION | 1 |
| GERENCIA | 1 |
| SUPERVISOR VENTAS | 1 |
| TESORERIA | 1 |

### `rol_permiso` — 21 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `rol_id` | integer | integer | sí | 0 |  | 7 |  |  |  |
| `permiso` | character varying | character varying | sí | 0 | 0 | 17 |  |  |  |

**`permiso`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| aprobar_creditos | 2 |
| realizar_corte | 2 |
| registrar_cobranzas | 2 |
| ver_reportes | 2 |
| * | 1 |
| ajustar_stock | 1 |
| anular_comprobantes | 1 |
| autorizar_bonificaciones | 1 |
| cerrar_liquidaciones | 1 |
| configurar_limites | 1 |
| facturar | 1 |
| pagar_proveedores | 1 |
| reasignar_pedidos | 1 |
| recibir_mercaderia | 1 |
| registrar_cargas | 1 |
| registrar_descargas | 1 |
| ver_liquidaciones | 1 |

### `usuario` — 14 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 14 |  |  |  |
| `nombre` | character varying | character varying | sí | 0 | 0 | 14 |  |  |  |
| `email` | character varying | character varying |  | 0 | 0 | 14 |  |  |  |
| `rol_id` | integer | integer |  | 0 |  | 7 |  |  |  |
| `activo` | boolean | boolean | sí | 0 |  | 1 |  |  |  |

**`nombre`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| ANDREA GAUNA | 1 |
| CANDELA ROMERO | 1 |
| CARLOS ALEGRE | 1 |
| DEPOSITOCTES | 1 |
| DEPOSITORCIA | 1 |
| ELIAS MONZON | 1 |
| GUSTAVO PEREYRA | 1 |
| JULIETA RIOS | 1 |
| LUCIA FRETES | 1 |
| MARCELO AGUIRRE | 1 |
| MARTIN SEGOVIA | 1 |
| PAOLA ACOSTA | 1 |
| RODRIGO VEGA | 1 |
| SUSANA BARRIOS | 1 |

**`email`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| andrea.gauna@distribudata.com.ar | 1 |
| candela.romero@distribudata.com.ar | 1 |
| carlos.alegre@distribudata.com.ar | 1 |
| depositoctes@distribudata.com.ar | 1 |
| depositorcia@distribudata.com.ar | 1 |
| elias.monzon@distribudata.com.ar | 1 |
| gustavo.pereyra@distribudata.com.ar | 1 |
| julieta.rios@distribudata.com.ar | 1 |
| lucia.fretes@distribudata.com.ar | 1 |
| marcelo.aguirre@distribudata.com.ar | 1 |
| martin.segovia@distribudata.com.ar | 1 |
| paola.acosta@distribudata.com.ar | 1 |
| rodrigo.vega@distribudata.com.ar | 1 |
| susana.barrios@distribudata.com.ar | 1 |

**`activo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| true | 14 |

### `deposito` — 2 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 2 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 2 |  |  |  |
| `ubicacion` | character varying | character varying |  | 0 | 0 | 2 |  |  |  |
| `sucursal_id` | integer | integer |  | 0 |  | 2 |  |  |  |

**`descripcion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| DEPOSITO CORRIENTES | 1 |
| DEPOSITO RESISTENCIA | 1 |

**`ubicacion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| AV. CASTELLI 4200, RESISTENCIA | 1 |
| PARQUE INDUSTRIAL, CORRIENTES | 1 |

### `medio_pago` — 5 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 5 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 5 |  |  |  |

**`descripcion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CHEQUE | 1 |
| EFECTIVO | 1 |
| MERCADO PAGO | 1 |
| TARJETA DE DEBITO | 1 |
| TRANSFERENCIA | 1 |

### `motivo_no_compra` — 9 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 9 |  |  |  |
| `descripcion` | character varying | character varying | sí | 0 | 0 | 9 |  |  |  |

**`descripcion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| BAJA VENTA | 1 |
| CERRADO | 1 |
| COMPRA A OTRO PROVEEDOR | 1 |
| LOCAL EN REFACCION | 1 |
| NO ESTA EL ENCARGADO | 1 |
| PRECIO ALTO | 1 |
| SIN DINERO | 1 |
| TIENE STOCK | 1 |
| VOLVER MAS TARDE | 1 |

### `reparto` — 7.676 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 7.676 |  |  |  |
| `chofer_id` | integer | integer | sí | 0 |  | 16 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 593 | 2024-01-03 | 2026-01-01 |  |
| `vehiculo` | character varying | character varying |  | 0 | 0 | 13 |  |  |  |
| `estado` | character varying | character varying | sí | 0 | 0 | 3 |  |  |  |

**`vehiculo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| FORD CARGO AD993PL | 593 |
| FORD F4000 AD552PR | 593 |
| IVECO AA907BX | 593 |
| IVECO AE402KD | 593 |
| IVECO AE402KF | 593 |
| M. BENZ AB123CD | 593 |
| M. BENZ AB124CD | 593 |
| M. BENZ AB125CD | 593 |
| M. BENZ AB126CD | 593 |
| M. BENZ AC481KT | 593 |
| M. BENZ AG115TR | 593 |
| M. BENZ AH207JX | 593 |
| DEPOSITO (RETIRA CLIENTE) | 560 |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| liquidado | 7.650 |
| abierto | 13 |
| en_ruta | 13 |

### `carga` — 14.345 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 14.345 |  |  |  |
| `reparto_id` | integer | integer | sí | 0 |  | 7.676 |  |  |  |
| `deposito_id` | integer | integer |  | 0 |  | 2 |  |  |  |
| `tipo` | character varying | character varying | sí | 0 | 0 | 2 |  |  |  |
| `fecha_hora` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 12.675 | 2024-01-02 15:00:00-03:00 | 2025-12-31 19:38:00-03:00 |  |
| `cantidad_pedidos` | integer | integer |  | 0 |  | 75 | 1 | 122 | 16,58 |
| `peso_total_kg` | numeric | numeric |  | 0 |  | 14.250 | 0,03 | 23.179,81 | 1.052,89 |
| `importe_total` | numeric | numeric |  | 0 |  | 14.340 | 0,00 | 20.358.805,66 | 2.012.753,30 |
| `estado` | character varying | character varying | sí | 0 | 0 | 3 |  |  |  |

**`tipo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| principal | 7.592 |
| adicional | 6.753 |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| liquidada | 14.297 |
| despachada | 24 |
| generada | 24 |

### `visita` — 438.950 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 438.950 |  |  |  |
| `vendedor_id` | integer | integer | sí | 0 |  | 31 |  |  |  |
| `cliente_id` | integer | integer | sí | 0 |  | 4.440 |  |  |  |
| `fecha_hora` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 426.236 | 2024-01-02 08:06:00-03:00 | 2026-01-01 00:27:30-03:00 |  |
| `duracion_seg` | integer | integer |  | 0 |  | 1.224 | -778 | 779 | 331,85 |
| `latitud` | numeric | numeric |  | 4.390 (1,0 %) |  | 99.238 | -27,58 | -27,31 | -27,46 |
| `longitud` | numeric | numeric |  | 4.390 (1,0 %) |  | 157.713 | -59,05 | -58,57 | -58,89 |
| `resultado` | character varying | character varying | sí | 0 | 0 | 2 |  |  |  |
| `motivo_no_compra_id` | integer | integer |  | 227.150 (51,7 %) |  | 9 |  |  |  |

**`resultado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| compra | 227.150 |
| no_compra | 211.800 |

### `registro_gps` — 351.226 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 351.226 |  |  |  |
| `vendedor_id` | integer | integer | sí | 0 |  | 31 |  |  |  |
| `fecha_hora` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 301.763 | 2024-01-02 08:00:01-03:00 | 2025-12-31 19:31:29-03:00 |  |
| `latitud` | numeric | numeric | sí | 0 |  | 87.528 | -27,58 | 0,00 | -27,33 |
| `longitud` | numeric | numeric | sí | 0 |  | 145.754 | -59,05 | 0,00 | -58,60 |

### `bonificacion` — 1.439 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 1.439 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 768 |  |  |  |
| `porcentaje_maximo` | numeric | numeric | sí | 0 |  | 132 | 2,41 | 50,00 | 12,45 |
| `cantidad_minima` | numeric | numeric |  | 238 (16,5 %) |  | 4 | 1,00 | 5,00 | 2,68 |
| `condiciones` | text | text |  | 0 | 0 | 98 |  |  |  |
| `vigencia_desde` | date | date | sí | 0 |  | 26 | 2023-10-01 | 2025-12-01 |  |
| `vigencia_hasta` | date | date |  | 119 (8,3 %) |  | 24 | 2024-01-31 | 2025-12-31 |  |

**`condiciones`: formas del texto** — 3 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `AAAAA 99/9999 - AAAAAAAA 9 AAAAAA A AAA` | 1.152 | Promo 01/2024 - llevando 1 bultos o mas | 239 | 1.390 |
| `AAAAAAA AAAAAAAAA AAA` | 238 | Acuerdo comercial CCU | 1 | 238 |
| `AAAAA AAAAAA AAAAAA 99%` | 49 | PROMO VERANO LEVITE 35% | 1.391 | 1.439 |

### `pedido` — 243.860 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 243.860 |  |  |  |
| `numero` | character varying | character varying |  | 0 | 0 | 243.616 |  |  |  |
| `cliente_id` | integer | integer | sí | 0 |  | 4.535 |  |  |  |
| `vendedor_id` | integer | integer | sí | 732 (0,3 %) |  | 33 |  |  |  |
| `vendedor_atribuido_id` | integer | integer |  | 233.473 (95,7 %) |  | 15 |  |  |  |
| `visita_id` | bigint | bigint |  | 19.195 (7,9 %) |  | 224.365 |  |  |  |
| `carga_id` | integer | integer |  | 5.797 (2,4 %) |  | 14.345 |  |  |  |
| `fecha_hora` | text | **timestamp with time zone** | sí | 0 | 0 | 221.268 |  |  |  |
| `fecha_entrega` | text | **date** |  | 0 | 0 | 2.812 |  |  |  |
| `origen` | character varying | character varying |  | 1.626 (0,7 %) | 0 | 8 |  |  |  |
| `condicion_venta` | character varying | character varying | sí | 0 | 0 | 4 |  |  |  |
| `importe_bruto` | text | **numeric** | sí | 0 | 119 | 238.686 |  |  |  |
| `importe_bonificacion` | text | **numeric** | sí | 0 | 108 | 169.757 |  |  |  |
| `importe_neto` | text | **numeric** | sí | 0 | 122 | 239.147 |  |  |  |
| `peso_kg` | text | **numeric** |  | 0 | 136 | 36.619 |  |  |  |
| `estado` | character varying | character varying | sí | 0 | 0 | 20 |  |  |  |
| `observaciones` | text | text |  | 243.860 (100,0 %) | 0 | 0 |  |  |  |

**`numero`: formas del texto** — 2 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `99999999` | 243.825 | 10000001 | 1 | 243.860 |
| `A999999` | 35 | T243582 | 243.582 | 243.616 |

**`fecha_hora`: formas del texto** (en limpio es `timestamp with time zone`: hay que convertirlo) — 5 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9999-99-99 99:99:99` | 174.073 | 2014-01-09 12:19:53 | 1 | 243.792 |
| `99/99/9999 99:99` | 67.137 | 01/01/2026 00:31 | 67 | 243.860 |
| `99-99-9999 99:99` | 920 | 01-02-2024 15:16 | 173 | 177.207 |
| `99999999` | 888 | 20240103 | 480 | 243.710 |
| `9999/99/99 99:99` | 842 | 2024/01/03 08:42 | 689 | 243.679 |

**`fecha_entrega`: formas del texto** (en limpio es `date`: hay que convertirlo) — 5 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9999-99-99` | 239.002 | 2014-01-09 | 1 | 243.859 |
| `9999/99/99` | 1.262 | 2024/01/03 | 85 | 243.764 |
| `99999999` | 1.247 | 20240103 | 216 | 243.855 |
| `99/99/9999` | 1.220 | 01/01/2026 | 286 | 243.860 |
| `99-99-9999` | 1.129 | 01-01-2026 | 43 | 243.779 |

**`origen`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| vendo | 220.201 |
| whatsapp | 14.610 |
| VENDO | 2.984 |
| telefono | 2.488 |
| oficina | 1.684 |
| *(nulo)* | 1.626 |
| WHATSAPP | 213 |
| TELEFONO | 29 |
| OFICINA | 25 |

**`condicion_venta`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| CONTADO | 106.852 |
| contado | 101.771 |
| CTA CTE | 18.598 |
| cuenta_corriente | 16.639 |

**`importe_bruto`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 11 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 229.530 | 100001.10 | 1 | 243.860 |
| `9,9` | 7.344 | 100050,52 | 37 | 243.857 |
| `9` | 2.665 | 0 | 118 | 243.662 |
| `9.9,9` | 2.432 | 100.052,79 | 114 | 243.798 |
| `$ 9.9` | 1.177 | $ 100085.94 | 723 | 243.808 |
| `A/A` | 278 | N/A | 1.443 | 243.087 |
| `-` | 132 | - | 23 | 243.588 |
| `AAAA` | 129 | NULL | 365 | 243.002 |
| `''` *(vacío)* | 119 | `''` *(vacío)* | 1.673 | 242.620 |
| `9.9.9,9` | 37 | 1.013.128,75 | 73.142 | 243.472 |
| `$ 9` | 17 | $ 1661079 | 7.584 | 212.540 |

**`importe_bonificacion`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 14 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 205.766 | 0.01 | 1 | 243.860 |
| `9` | 23.803 | 0 | 3 | 243.859 |
| `9,9` | 6.587 | 0,01 | 66 | 243.847 |
| `-9` | 4.084 | -0 | 15 | 243.841 |
| `9.9,9` | 1.808 | 10.020,14 | 28 | 243.762 |
| `$ 9.9` | 1.063 | $ 10011.51 | 789 | 243.851 |
| `A/A` | 213 | N/A | 296 | 243.759 |
| `AAAA` | 131 | NULL | 1.546 | 243.734 |
| `-` | 127 | - | 1.808 | 243.422 |
| `''` *(vacío)* | 108 | `''` *(vacío)* | 3.220 | 243.689 |
| `$ 9` | 106 | $ 0 | 506 | 240.030 |
| `-9.9` | 46 | -0.01 | 10.714 | 20.544 |
| *(otras 2)* | | | | |

**`importe_neto`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 11 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 229.860 | 100000.08 | 1 | 243.860 |
| `9,9` | 7.142 | 100036,66 | 83 | 243.851 |
| `9` | 2.584 | 0 | 99 | 243.818 |
| `9.9,9` | 2.415 | 100.266,10 | 45 | 243.707 |
| `$ 9.9` | 1.220 | $ 100185.35 | 277 | 243.029 |
| `A/A` | 236 | N/A | 1.158 | 243.846 |
| `-` | 125 | - | 2.785 | 242.876 |
| `AAAA` | 124 | NULL | 205 | 241.265 |
| `''` *(vacío)* | 122 | `''` *(vacío)* | 65 | 242.561 |
| `9.9.9,9` | 22 | 1.013.413,59 | 3.363 | 231.989 |
| `$ 9` | 10 | $ 104655 | 8.409 | 212.781 |

**`peso_kg`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 10 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 233.158 | 0.01 | 2 | 243.860 |
| `9,9` | 7.222 | 0,03 | 1 | 243.793 |
| `9` | 1.656 | 0 | 26 | 243.655 |
| `$ 9.9` | 1.205 | $ 0.03 | 62 | 243.621 |
| `A/A` | 253 | N/A | 616 | 243.852 |
| `''` *(vacío)* | 136 | `''` *(vacío)* | 441 | 241.732 |
| `-` | 117 | - | 1.979 | 240.262 |
| `AAAA` | 100 | NULL | 4.948 | 243.738 |
| `9.9,9` | 7 | 1.064,89 | 20.023 | 213.175 |
| `$ 9` | 6 | $ 1 | 37.794 | 242.321 |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| entregado | 223.369 |
| rechazado | 11.863 |
| cancelado | 5.741 |
| Entregado | 577 |
| ENTREGADO | 571 |
| entregado  | 558 |
| ENTREGADO   | 543 |
| en_carga | 448 |
| rechazado  | 40 |
| Rechazado | 36 |
| RECHAZADO | 34 |
| Cancelado | 21 |
| RECHAZADO   | 16 |
| CANCELADO   | 14 |
| cancelado  | 13 |
| CANCELADO | 8 |
| En_carga | 4 |
| EN_CARGA   | 2 |
| en_carga  | 1 |
| EN_CARGA | 1 |

### `pedido_detalle` — 1.521.419 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 1.521.419 |  |  |  |
| `pedido_id` | bigint | bigint | sí | 0 |  | 244.611 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 2.305 |  |  |  |
| `cantidad` | text | **numeric** | sí | 0 | 730 | 180 |  |  |  |
| `unidad_medida` | character varying | character varying | sí | 0 | 0 | 14 |  |  |  |
| `cantidad_unidades` | text | **numeric** | sí | 0 | 770 | 311 |  |  |  |
| `precio_unitario` | text | **numeric** | sí | 0 | 785 | 144.361 |  |  |  |
| `porcentaje_bonificacion` | text | **numeric** | sí | 0 | 777 | 1.083 |  |  |  |
| `bonificacion_id` | integer | integer |  | 933.334 (61,3 %) |  | 1.360 |  |  |  |
| `subtotal` | text | **numeric** | sí | 0 | 719 | 413.428 |  |  |  |

**`cantidad`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 9 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9` | 1.506.621 | 1 | 1 | 1.521.419 |
| `$ 9` | 7.591 | $ 1 | 246 | 1.521.344 |
| `-9` | 3.380 | -1 | 1.115 | 1.521.386 |
| `A/A` | 1.526 | N/A | 798 | 1.520.952 |
| `-` | 789 | - | 1.669 | 1.517.582 |
| `AAAA` | 766 | NULL | 4.148 | 1.519.301 |
| `''` *(vacío)* | 730 | `''` *(vacío)* | 293 | 1.520.751 |
| `$ -9` | 15 | $ -1 | 70.574 | 1.465.831 |
| `9.9,9` | 1 | 1.700,00 | 1.089.890 | 1.089.890 |

**`unidad_medida`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| unidad | 775.922 |
| bulto | 715.024 |
| unid | 3.224 |
| UNIDAD | 3.215 |
| Unidad | 3.132 |
| u | 3.114 |
| UN | 3.101 |
| BTO | 2.988 |
| BULTO | 2.941 |
| bto | 2.934 |
| bultos | 2.907 |
| Bulto | 2.871 |
| pallet | 45 |
| pal | 1 |

**`cantidad_unidades`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 9 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9` | 1.509.650 | 1 | 1 | 1.521.419 |
| `$ 9` | 7.681 | $ 1 | 85 | 1.520.830 |
| `A/A` | 1.503 | N/A | 600 | 1.520.921 |
| `''` *(vacío)* | 770 | `''` *(vacío)* | 979 | 1.519.310 |
| `-` | 736 | - | 1.170 | 1.516.336 |
| `AAAA` | 703 | NULL | 2.086 | 1.520.453 |
| `-9` | 373 | -1 | 51.437 | 1.463.308 |
| `$ -9` | 2 | $ -2 | 84.011 | 84.569 |
| `9.9,9` | 1 | 3.600,00 | 1.039.373 | 1.039.373 |

**`precio_unitario`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 10 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 1.433.996 | 1000.02 | 1 | 1.521.419 |
| `9,9` | 45.407 | 1000,15 | 145 | 1.521.400 |
| `9` | 17.207 | 0 | 150 | 1.521.390 |
| `9.9,9` | 13.225 | 1.000,15 | 6 | 1.521.271 |
| `$ 9.9` | 7.618 | $ 1000.29 | 139 | 1.521.217 |
| `A/A` | 1.556 | N/A | 340 | 1.521.365 |
| `''` *(vacío)* | 785 | `''` *(vacío)* | 995 | 1.521.150 |
| `AAAA` | 779 | NULL | 1.700 | 1.521.387 |
| `-` | 764 | - | 576 | 1.518.758 |
| `$ 9` | 82 | $ 0 | 23.390 | 1.515.134 |

**`porcentaje_bonificacion`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 12 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9` | 1.061.071 | 0 | 2 | 1.521.418 |
| `9.9` | 435.370 | 10.01 | 6 | 1.521.419 |
| `9,9` | 13.400 | 10,01 | 44 | 1.521.140 |
| `$ 9` | 5.204 | $ 0 | 178 | 1.521.231 |
| `$ 9.9` | 2.210 | $ 10.34 | 882 | 1.519.033 |
| `A/A` | 1.591 | N/A | 1 | 1.520.082 |
| `''` *(vacío)* | 777 | `''` *(vacío)* | 1.162 | 1.514.888 |
| `-` | 728 | - | 2.417 | 1.519.598 |
| `AAAA` | 711 | NULL | 4.343 | 1.520.831 |
| `-9` | 354 | -10 | 1.276 | 1.519.991 |
| `$ -9` | 2 | $ -10 | 15.412 | 1.301.960 |
| `9.9,9` | 1 | 1.000,00 | 1.034.263 | 1.034.263 |

**`subtotal`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 14 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 1.425.312 | 0.34 | 1 | 1.521.418 |
| `9,9` | 44.804 | 10000,83 | 83 | 1.521.391 |
| `9` | 25.018 | 0 | 34 | 1.521.419 |
| `9.9,9` | 14.735 | 10.001,86 | 90 | 1.521.345 |
| `$ 9.9` | 7.482 | $ 10000.33 | 156 | 1.521.195 |
| `A/A` | 1.511 | N/A | 529 | 1.521.183 |
| `AAAA` | 800 | NULL | 609 | 1.518.732 |
| `''` *(vacío)* | 719 | `''` *(vacío)* | 753 | 1.521.047 |
| `-` | 718 | - | 10.164 | 1.513.937 |
| `-9.9` | 186 | -103140.49 | 64.635 | 121.711 |
| `$ 9` | 127 | $ 0 | 3.587 | 1.521.196 |
| `$ -9.9` | 3 | $ -23801.65 | 87.465 | 116.458 |
| *(otras 2)* | | | | |

### `autorizacion_bonificacion` — 37.267 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 37.267 |  |  |  |
| `pedido_detalle_id` | bigint | bigint | sí | 0 |  | 37.267 |  |  |  |
| `porcentaje_solicitado` | numeric | numeric | sí | 0 |  | 443 | 5,00 | 70,00 | 19,21 |
| `porcentaje_autorizado` | numeric | numeric |  | 1.541 (4,1 %) |  | 631 | 0,00 | 70,00 | 15,52 |
| `estado` | character varying | character varying | sí | 0 | 0 | 4 |  |  |  |
| `usuario_id` | integer | integer |  | 0 |  | 3 |  |  |  |
| `fecha_solicitud` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 33.677 | 2024-01-02 08:23:15-03:00 | 2025-12-31 22:28:25-03:00 |  |
| `fecha_resolucion` | timestamp with time zone | timestamp with time zone |  | 0 |  | 32.385 | 2024-01-02 09:08:15-03:00 | 2025-12-31 22:30:25-03:00 |  |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| aprobada | 20.482 |
| corregida | 9.304 |
| rechazada | 5.940 |
| pedido_cancelado | 1.541 |

### `configuracion_crediticia` — 623 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `cliente_id` | integer | integer | sí | 0 |  | 623 |  |  |  |
| `limite_monetario` | numeric | numeric |  | 0 |  | 597 | 85.000,00 | 315.758.000,00 | 4.347.105,94 |
| `max_comprobantes_impagos` | integer | integer |  | 0 |  | 17 | 2 | 18 | 5,62 |
| `max_dias_vencidos` | integer | integer |  | 0 |  | 4 | 10 | 30 | 18,61 |

### `autorizacion_crediticia` — 14.094 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 14.094 |  |  |  |
| `cliente_id` | integer | integer | sí | 0 |  | 462 |  |  |  |
| `pedido_id` | bigint | bigint | sí | 0 |  | 14.094 |  |  |  |
| `motivo` | character varying | character varying | sí | 0 | 0 | 3 |  |  |  |
| `importe_solicitado` | numeric | numeric |  | 0 |  | 14.091 | 357,53 | 11.295.005,12 | 318.595,19 |
| `estado` | character varying | character varying | sí | 0 | 0 | 3 |  |  |  |
| `usuario_id` | integer | integer |  | 0 |  | 2 |  |  |  |
| `fecha_solicitud` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 14.082 | 2024-01-17 19:24:56-03:00 | 2025-12-31 22:29:25-03:00 |  |
| `fecha_resolucion` | timestamp with time zone | timestamp with time zone |  | 0 |  | 12.963 | 2024-01-17 20:08:56-03:00 | 2025-12-31 23:23:25-03:00 |  |

**`motivo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| dias_vencidos | 11.610 |
| comprobantes_impagos | 1.866 |
| limite_monetario | 618 |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| aprobada | 9.837 |
| rechazada | 3.146 |
| pedido_cancelado | 1.111 |

### `comision` — 706 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 706 |  |  |  |
| `vendedor_id` | integer | integer | sí | 0 |  | 31 |  |  |  |
| `periodo_desde` | date | date | sí | 0 |  | 24 | 2024-01-01 | 2025-12-01 |  |
| `periodo_hasta` | date | date | sí | 0 |  | 24 | 2024-01-31 | 2025-12-31 |  |
| `porcentaje` | numeric | numeric | sí | 0 |  | 4 | 1,50 | 3,00 | 2,21 |
| `importe_venta_valido` | numeric | numeric | sí | 0 |  | 706 | 584.407,56 | 137.540.797,01 | 37.894.267,27 |
| `importe_comision` | numeric | numeric | sí | 0 |  | 706 | 11.688,15 | 4.126.223,91 | 832.353,45 |

### `carga_detalle` — 1.097.933 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 1.097.933 |  |  |  |
| `carga_id` | integer | integer | sí | 0 |  | 14.345 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `cantidad_unidades` | numeric | numeric | sí | 0 |  | 535 | 1,00 | 7.680,00 | 18,69 |

### `descarga` — 14.297 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 14.297 |  |  |  |
| `carga_id` | integer | integer | sí | 0 |  | 14.297 |  |  |  |
| `fecha_hora` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 12.558 | 2024-01-04 08:01:00-03:00 | 2025-12-31 09:27:00-03:00 |  |
| `usuario_id` | integer | integer |  | 0 |  | 3 |  |  |  |
| `estado` | character varying | character varying | sí | 0 | 0 | 1 |  |  |  |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| cerrada | 14.297 |

### `descarga_detalle` — 99.315 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 99.315 |  |  |  |
| `descarga_id` | integer | integer | sí | 0 |  | 11.347 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `cantidad_retornada` | numeric | numeric | sí | 0 |  | 152 | 1,00 | 936,00 | 13,43 |

### `stock` — 1.980 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `deposito_id` | integer | integer | sí | 0 |  | 2 |  |  |  |
| `cantidad_disponible` | numeric | numeric | sí | 0 |  | 631 | 0,00 | 13.051,00 | 346,70 |
| `cantidad_comprometida` | numeric | numeric | sí | 0 |  | 1 | 0,00 | 0,00 | 0,00 |

### `compra` — 5.173 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 5.173 |  |  |  |
| `proveedor_id` | integer | integer | sí | 0 |  | 26 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 491 | 2024-01-02 | 2025-12-31 |  |
| `numero_comprobante` | character varying | character varying |  | 0 | 0 | 5.173 |  |  |  |
| `importe_total` | numeric | numeric | sí | 0 |  | 5.168 | 5.789,52 | 138.620.678,53 | 4.639.980,20 |

**`numero_comprobante`: formas del texto** — 1 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `A-9999-99999999` | 5.173 | A-0001-00010007 | 1 | 5.173 |

### `compra_detalle` — 125.047 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 125.047 |  |  |  |
| `compra_id` | integer | integer | sí | 0 |  | 5.173 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `cantidad_unidades` | numeric | numeric | sí | 0 |  | 583 | 1,00 | 15.732,00 | 154,47 |
| `costo_unitario` | numeric | numeric | sí | 0 |  | 15.796 | 120,83 | 122.187,49 | 2.471,20 |

### `remito_ingreso` — 5.137 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 5.137 |  |  |  |
| `proveedor_id` | integer | integer | sí | 0 |  | 26 |  |  |  |
| `compra_id` | integer | integer |  | 0 |  | 5.137 |  |  |  |
| `deposito_id` | integer | integer | sí | 0 |  | 2 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 620 | 2024-01-05 | 2025-12-31 |  |
| `numero_remito` | character varying | character varying | sí | 0 | 0 | 5.137 |  |  |  |

**`numero_remito`: formas del texto** — 1 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `A-9999-99999999` | 5.137 | R-0001-00050027 | 1 | 5.137 |

### `remito_detalle` — 121.973 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 121.973 |  |  |  |
| `remito_ingreso_id` | integer | integer | sí | 0 |  | 5.137 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `cantidad_unidades` | numeric | numeric | sí | 0 |  | 576 | 1,00 | 14.892,00 | 153,59 |

### `movimiento_stock` — 1.339.656 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 1.339.656 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `deposito_id` | integer | integer | sí | 0 |  | 2 |  |  |  |
| `fecha_hora` | timestamp with time zone | timestamp with time zone | sí | 0 |  | 89.968 | 2024-01-01 07:00:00-03:00 | 2025-12-31 19:58:00-03:00 |  |
| `cantidad` | numeric | numeric | sí | 0 |  | 1.228 | -7.680,00 | 46.560,00 | 0,51 |
| `tipo` | character varying | character varying | sí | 0 | 0 | 15 |  |  |  |
| `carga_id` | integer | integer |  | 142.408 (10,6 %) |  | 14.345 |  |  |  |
| `descarga_id` | integer | integer |  | 1.240.341 (92,6 %) |  | 11.347 |  |  |  |
| `remito_ingreso_id` | integer | integer |  | 1.217.683 (90,9 %) |  | 5.137 |  |  |  |
| `usuario_id` | integer | integer |  | 0 |  | 4 |  |  |  |

**`tipo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| carga | 1.086.921 |
| ingreso_compra | 120.787 |
| descarga | 98.359 |
| ajuste | 13.555 |
| devolucion | 6.637 |
| Carga | 5.508 |
| CARGA | 5.504 |
| Ingreso_compra | 605 |
| INGRESO_COMPRA | 581 |
| DESCARGA | 487 |
| Descarga | 469 |
| Ajuste | 79 |
| AJUSTE | 71 |
| DEVOLUCION | 55 |
| Devolucion | 38 |

### `comprobante` — 288.941 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 288.941 |  |  |  |
| `cliente_id` | integer | integer | sí | 0 |  | 4.207 |  |  |  |
| `pedido_id` | bigint | bigint |  | 0 |  | 237.789 |  |  |  |
| `tipo` | character varying | character varying | sí | 0 | 0 | 4 |  |  |  |
| `letra` | character | character |  | 0 | 0 | 2 |  |  |  |
| `punto_venta` | integer | integer | sí | 0 |  | 2 | 100 | 200 | 136,17 |
| `numero` | bigint | bigint | sí | 0 |  | 168.174 | 1 | 168174 | 59.601,72 |
| `fecha` | text | **date** | sí | 0 | 0 | 2.342 |  |  |  |
| `fecha_vencimiento` | text | **date** |  | 952 (0,3 %) | 0 | 3.156 |  |  |  |
| `importe_total` | text | **numeric** | sí | 0 | 169 | 264.035 |  |  |  |
| `condicion_venta` | character varying | character varying | sí | 0 | 0 | 2 |  |  |  |

**`tipo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| FC | 235.659 |
| NC | 50.393 |
| FCVTA | 2.366 |
| DVVTA | 523 |

**`letra`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| B | 260.583 |
| A | 28.358 |

**`fecha`: formas del texto** (en limpio es `date`: hay que convertirlo) — 5 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9999-99-99` | 205.075 | 2014-01-23 | 1 | 288.862 |
| `99/99/9999` | 80.775 | 01/02/2024 | 357 | 288.941 |
| `99999999` | 1.058 | 20240102 | 145 | 288.700 |
| `99-99-9999` | 1.033 | 01-02-2024 | 629 | 288.747 |
| `9999/99/99` | 1.000 | 2024/01/02 | 381 | 209.197 |

**`fecha_vencimiento`: formas del texto** (en limpio es `date`: hay que convertirlo) — 5 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9999-99-99` | 282.201 | 2014-02-08 | 2 | 288.941 |
| `99999999` | 1.478 | 20240102 | 50 | 288.771 |
| `99/99/9999` | 1.467 | 01/02/2024 | 1 | 288.791 |
| `9999/99/99` | 1.427 | 2024/01/02 | 238 | 288.373 |
| `99-99-9999` | 1.416 | 01-01-2025 | 63 | 288.578 |

**`importe_total`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 11 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 272.189 | 100001.53 | 1 | 288.941 |
| `9,9` | 8.579 | 100004,26 | 47 | 288.939 |
| `9` | 3.144 | 0 | 313 | 288.908 |
| `9.9,9` | 2.802 | 100.000,08 | 55 | 288.886 |
| `$ 9.9` | 1.409 | $ 100351.41 | 58 | 288.861 |
| `A/A` | 317 | N/A | 474 | 287.003 |
| `''` *(vacío)* | 169 | `''` *(vacío)* | 3.743 | 287.824 |
| `AAAA` | 146 | NULL | 74 | 288.135 |
| `-` | 137 | - | 3.341 | 287.584 |
| `9.9.9,9` | 33 | 1.018.660,98 | 80.499 | 286.999 |
| `$ 9` | 16 | $ 11660 | 26.425 | 274.186 |

**`condicion_venta`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| contado | 249.664 |
| cuenta_corriente | 39.277 |

### `rechazo` — 44.133 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 44.133 |  |  |  |
| `pedido_id` | bigint | bigint | sí | 0 |  | 44.133 |  |  |  |
| `cliente_id` | integer | integer | sí | 0 |  | 3.992 |  |  |  |
| `carga_id` | integer | integer |  | 0 |  | 11.498 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 592 | 2024-01-03 | 2025-12-31 |  |
| `tipo` | character varying | character varying | sí | 0 | 0 | 2 |  |  |  |
| `importe_rechazado` | numeric | numeric | sí | 0 |  | 38.850 | 168,42 | 6.539.064,75 | 44.392,35 |
| `motivo` | character varying | character varying |  | 0 | 0 | 86 |  |  |  |

**`tipo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| parcial | 32.162 |
| total | 11.971 |

**`motivo`**: texto libre, 51 formas distintas.

### `devolucion` — 43.515 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 43.515 |  |  |  |
| `pedido_id` | bigint | bigint |  | 0 |  | 37.455 |  |  |  |
| `comprobante_id` | bigint | bigint |  | 0 |  | 38.892 |  |  |  |
| `producto_id` | integer | integer | sí | 0 |  | 990 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 625 | 2024-01-03 | 2025-12-31 |  |
| `cantidad_unidades` | numeric | numeric | sí | 0 |  | 137 | 1,00 | 1.009,00 | 10,07 |
| `importe` | numeric | numeric | sí | 0 |  | 34.926 | 0,00 | 876.215,85 | 14.647,90 |
| `motivo` | character varying | character varying |  | 0 | 0 | 14 |  |  |  |

**`motivo`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| NO LO QUIERE | 8.606 |
| MAL ESTADO/VENCIDO | 7.465 |
| ROTURA | 5.316 |
| VENCIMIENTO CORTO | 4.439 |
| NO PIDIO | 4.401 |
| DIFERENCIA DE PRECIO | 4.389 |
| SIN STOCK | 4.162 |
| ERRORES DE CARGA | 3.151 |
| SIN ENVASES | 1.427 |
| SIN DINERO | 104 |
| NO VISITADO | 21 |
| CERRADO | 20 |
| ERRORES DE DESCARGA | 10 |
| ZONA PELIGROSA | 4 |

### `liquidacion` — 14.297 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 14.297 |  |  |  |
| `reparto_id` | integer | integer | sí | 0 |  | 7.650 |  |  |  |
| `carga_id` | integer | integer |  | 0 |  | 14.297 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 591 | 2024-01-04 | 2025-12-31 |  |
| `importe_original` | numeric | numeric | sí | 0 |  | 14.292 | 0,00 | 20.358.805,66 | 2.008.268,03 |
| `importe_rechazos` | numeric | numeric | sí | 0 |  | 6.743 | 0,00 | 6.539.064,75 | 95.020,36 |
| `importe_devoluciones` | numeric | numeric | sí | 0 |  | 10.486 | 0,00 | 1.268.584,37 | 41.822,00 |
| `importe_cuenta_corriente` | numeric | numeric | sí | 0 |  | 10.078 | 0,00 | 15.295.040,55 | 512.676,26 |
| `importe_gastos` | numeric | numeric | sí | 0 |  | 7.045 | 0,00 | 212.111,40 | 33.719,40 |
| `importe_cobrado` | numeric | numeric | sí | 0 |  | 14.053 | -3.546,06 | 13.303.132,71 | 1.324.639,79 |
| `diferencia` | numeric | numeric |  | 0 |  | 1.605 | -60.595,61 | 9.314,55 | -390,21 |
| `estado` | character varying | character varying | sí | 0 | 0 | 1 |  |  |  |
| `usuario_id` | integer | integer |  | 43 (0,3 %) |  | 2 |  |  |  |
| `fecha_cierre` | timestamp with time zone | timestamp with time zone |  | 0 |  | 13.931 | 2024-01-04 11:06:00-03:00 | 2025-12-31 18:42:00-03:00 |  |

**`estado`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| cerrada | 14.297 |

### `liquidacion_detalle` — 73.255 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 73.255 |  |  |  |
| `liquidacion_id` | integer | integer | sí | 0 |  | 14.292 |  |  |  |
| `concepto` | character varying | character varying | sí | 0 | 0 | 6 |  |  |  |
| `medio_pago_id` | integer | integer |  | 41.176 (56,2 %) |  | 3 |  |  |  |
| `importe` | numeric | numeric | sí | 0 |  | 73.001 | -191.115,74 | 15.295.040,55 | 391.796,47 |
| `observacion` | character varying | character varying |  | 59.484 (81,2 %) | 0 | 6 |  |  |  |

**`concepto`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| cobro | 32.079 |
| gasto | 12.166 |
| devolucion | 10.586 |
| cuenta_corriente | 10.077 |
| rechazo | 6.742 |
| ajuste | 1.605 |

**`observacion`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| *(nulo)* | 59.484 |
| COMBUSTIBLE | 7.044 |
| VIATICO AYUDANTE | 4.190 |
| FALTANTE | 1.129 |
| GOMERIA / REPARACION | 584 |
| SOBRANTE | 476 |
| ESTACIONAMIENTO / PEAJE | 348 |

### `gasto` — 12.166 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 12.166 |  |  |  |
| `liquidacion_id` | integer | integer | sí | 0 |  | 7.044 |  |  |  |
| `concepto` | character varying | character varying | sí | 0 | 0 | 4 |  |  |  |
| `importe` | numeric | numeric | sí | 0 |  | 12.153 | 1.581,99 | 123.473,13 | 39.625,71 |

**`concepto`: valores y cuántas veces aparece cada uno**

| Valor | Filas |
| --- | ---: |
| COMBUSTIBLE | 7.044 |
| VIATICO AYUDANTE | 4.190 |
| GOMERIA / REPARACION | 584 |
| ESTACIONAMIENTO / PEAJE | 348 |

### `cobranza` — 226.285 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | bigint | bigint | sí | 0 |  | 226.285 |  |  |  |
| `cliente_id` | integer | integer | sí | 0 |  | 4.202 |  |  |  |
| `liquidacion_id` | integer | integer |  | 30.159 (13,3 %) |  | 14.054 |  |  |  |
| `fecha` | text | **date** | sí | 0 | 0 | 2.773 |  |  |  |
| `importe` | text | **numeric** | sí | 0 | 127 | 220.800 |  |  |  |
| `medio_pago_id` | integer | integer | sí | 0 |  | 4 |  |  |  |
| `usuario_id` | integer | integer |  | 0 |  | 2 |  |  |  |

**`fecha`: formas del texto** (en limpio es `date`: hay que convertirlo) — 5 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9999-99-99` | 221.535 | 2014-01-09 | 1 | 226.285 |
| `99/99/9999` | 1.359 | 01/01/2025 | 6 | 226.261 |
| `99-99-9999` | 1.157 | 01-01-2025 | 50 | 226.280 |
| `9999/99/99` | 1.139 | 2024/01/03 | 77 | 226.081 |
| `99999999` | 1.095 | 20240103 | 59 | 225.995 |

**`importe`: formas del texto** (en limpio es `numeric`: hay que convertirlo). Cada grupo de dígitos se muestra como un solo 9 — 11 formas distintas

| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |
| --- | ---: | --- | ---: | ---: |
| `9.9` | 213.184 | 100002.48 | 1 | 226.285 |
| `9,9` | 6.720 | 100022,15 | 13 | 226.283 |
| `9` | 2.364 | 10017 | 239 | 226.146 |
| `9.9,9` | 2.263 | 100.005,73 | 49 | 226.239 |
| `$ 9.9` | 1.135 | $ 100197.73 | 148 | 226.265 |
| `A/A` | 232 | N/A | 140 | 225.244 |
| `''` *(vacío)* | 127 | `''` *(vacío)* | 550 | 224.835 |
| `AAAA` | 115 | NULL | 762 | 222.400 |
| `-` | 98 | - | 5.528 | 222.812 |
| `9.9.9,9` | 32 | 1.014.062,37 | 10.638 | 225.327 |
| `$ 9` | 15 | $ 118050 | 8.026 | 196.238 |

### `imputacion_cobranza` — 226.285 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `cobranza_id` | bigint | bigint | sí | 0 |  | 226.285 |  |  |  |
| `comprobante_id` | bigint | bigint | sí | 0 |  | 223.712 |  |  |  |
| `importe_imputado` | numeric | numeric | sí | 0 |  | 220.938 | 208,92 | 9.241.986,00 | 116.759,19 |

### `pago_proveedor` — 5.801 filas

| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |
| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |
| `id` | integer | integer | sí | 0 |  | 5.801 |  |  |  |
| `proveedor_id` | integer | integer | sí | 0 |  | 26 |  |  |  |
| `compra_id` | integer | integer |  | 0 |  | 4.865 |  |  |  |
| `fecha` | date | date | sí | 0 |  | 706 | 2024-01-23 | 2025-12-31 |  |
| `importe` | numeric | numeric | sí | 0 |  | 4.890 | 4.929,90 | 97.112.843,51 | 3.803.487,94 |
| `medio_pago_id` | integer | integer | sí | 0 |  | 2 |  |  |  |

