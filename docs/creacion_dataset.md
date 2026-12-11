# Creación del dataset transaccional de Distribudata

Este documento registra en detalle cómo se armó la base transaccional del proyecto: de dónde salió, cómo
se diseñó el modelo, cómo se generaron los datos y por qué están sucios. La versión breve, que sirve de
fuente para el README, está en [`resumen_proyecto.md`](resumen_proyecto.md).

**Resultado:** una base PostgreSQL de 47 tablas y unos 6,5 millones de filas que simula 24 meses de operación
(enero 2024 a diciembre 2025) de **Distribudata**, una distribuidora mayorista ficticia del NEA con dos
sucursales, Corrientes y Resistencia.

---

## 1. Por qué un dataset propio

La consigna pide una base transaccional con varias tablas, al menos una relación N:N y miles de registros.
Las bases de ejemplo (como Northwind) cumplen, pero son chicas, están limpias y no reflejan un negocio real
de Argentina. Se buscó una base que:

- represente un negocio real, con reglas de negocio reales;
- tenga volumen suficiente para que el modelo analítico y los índices importen;
- abarque un período largo, con meses para comparar;
- esté sucia, para practicar la limpieza como ocurre con los datos de un ERP de verdad.

## 2. Origen y anonimización

El punto de partida fueron dos insumos de una distribuidora real que trabaja con un ERP comercial de
distribución (Chess ERP):

1. **Un relevamiento funcional** escrito por la empresa: qué entidades maneja el sistema, cómo es la
   operación diaria (preventa, autorización, corte, carga, reparto, descarga, liquidación) y sus reglas de
   negocio.
2. **Un mes de ventas reales** (febrero 2024): una exportación del reporte de comprobantes del ERP, con unas
   29.000 líneas de facturas y notas de crédito de bebidas de una sucursal.

La empresa de origen es **anónima**: no se usa su nombre en ningún archivo y se reemplazaron por valores
ficticios los nombres de sucursales, depósitos, vendedores, usuarios, dominios de correo, patentes de
camiones y el nombre comercial del proveedor que la incluía. Se conservan los datos de los clientes del mes
real y los productos y precios de ese mes.

## 3. Modelo transaccional

El modelo se diseñó a partir del relevamiento, sin acceso a la estructura real de la base del ERP. Por eso
los nombres de tablas y columnas son conceptuales y no coinciden con los del sistema original.

### 3.1 Tablas por área

| Área | Tablas |
| --- | --- |
| Maestros (18) | sucursal, zona, vendedor, chofer, cliente, cliente_dia_visita, proveedor, familia_producto, marca, producto, lista_precios, precio_producto, rol, rol_permiso, usuario, deposito, medio_pago, motivo_no_compra |
| Comercial (9) | visita, registro_gps, pedido, pedido_detalle, bonificacion, autorizacion_bonificacion, configuracion_crediticia, autorizacion_crediticia, comision |
| Logística y stock (11) | reparto, carga, carga_detalle, descarga, descarga_detalle, stock, movimiento_stock, compra, compra_detalle, remito_ingreso, remito_detalle |
| Financiero (9) | comprobante, rechazo, devolucion, liquidacion, liquidacion_detalle, gasto, cobranza, imputacion_cobranza, pago_proveedor |

El DER está en [`sql/transaccional/distribudata.dbml`](../sql/transaccional/distribudata.dbml) (se visualiza en dbdiagram.io).

### 3.2 Relaciones N:N

- **Pedido ↔ producto**, resuelta con `pedido_detalle`: un pedido tiene muchos productos y un producto aparece en muchos pedidos.
- **Carga ↔ producto**, con `carga_detalle`; **compra ↔ producto**, con `compra_detalle`.
- **Cobranza ↔ comprobante**, con `imputacion_cobranza`: una cobranza puede cancelar varias facturas y una factura puede pagarse en varias cobranzas.
- **Rol ↔ permiso**, con `rol_permiso`; **cliente ↔ día de visita**, con `cliente_dia_visita`.

### 3.3 Decisiones de diseño

- **Reparto, carga, descarga y liquidación son entidades distintas**, como pide el relevamiento: un reparto (chofer + día) puede tener una carga principal y otra adicional, cada carga tiene su descarga y su liquidación.
- **Vendedor registrado y vendedor atribuido**: `pedido.vendedor_id` es el vendedor asignado al cliente y `vendedor_atribuido_id`, el que vendió de verdad cuando hubo una cobertura (vacaciones, cambio de zona).
- **Visita y venta son independientes**: hay pedidos sin visita (WhatsApp, teléfono, mostrador) y visitas sin pedido.
- **Unidades normalizadas**: cada línea guarda la cantidad como se vendió (unidad, bulto o pallet) y además `cantidad_unidades`.
- **La cuenta corriente no es una tabla**: el saldo, la deuda vencida y los comprobantes pendientes se calculan en la vista `v_cuenta_corriente` a partir de comprobantes e imputaciones, para que nunca queden desincronizados.
- **La diferencia de la liquidación es una columna calculada** (negativo = faltante, positivo = sobrante).

## 4. Generación de los datos

Los datos se generaron con un simulador escrito en Python (pandas y numpy), con asistencia de IA para el
desarrollo. El simulador recorre los 731 días del período y reproduce la operación diaria de la distribuidora.

### 4.1 Calibración con el mes real

Antes de simular se midió el mes real: líneas por pedido, cantidades por línea, frecuencia de compra por
cliente, bonificaciones, mezcla de condiciones de venta y motivos de rechazo. Esas medidas fijan los
parámetros del simulador, de modo que los meses inventados tienen las mismas proporciones que el real.

### 4.2 Catálogo y maestros

- **990 productos** en 29 familias: las 182 bebidas del mes real y 808 productos de almacén, galletitas, golosinas, snacks, limpieza y perfumería, con marcas reales del mercado argentino y precios de referencia de febrero 2024.
- **26 proveedores**, cada uno con su plazo de pago.
- **Unos 4.200 clientes**: los 2.031 del mes real más clientes inventados en Corrientes y Resistencia, con altas y bajas a lo largo del período.
- **33 vendedores, 30 zonas, 12 camiones y 16 choferes.**
- Listas de precios, usuarios del sistema con roles y permisos, medios de pago y motivos de no compra.

### 4.3 La operación día a día

Para cada día hábil (sin domingos ni feriados nacionales) el simulador hace, en orden:

1. **Preventa:** cada vendedor visita a los clientes que tienen ese día de visita; cada visita termina o no en pedido. También hay pedidos remotos y ventas de mostrador. Se registran las visitas y puntos de GPS del vendedor.
2. **Autorizaciones:** si una bonificación supera la permitida o un cliente en cuenta corriente supera su límite de crédito, se genera una autorización que se aprueba, se corrige o cancela el pedido.
3. **Corte y carga:** los pedidos se agrupan por camión; los posteriores a las 14 h van en una carga adicional. La carga descuenta stock; si no alcanza, el faltante termina en rechazo por falta de stock.
4. **Facturación y entrega:** se emite la factura; en la entrega puede haber rechazos totales o parciales y devoluciones, que generan notas de crédito.
5. **Descarga y liquidación:** lo que vuelve reingresa al stock y se cierra la liquidación de cada carga, con cobros por medio de pago, gastos del reparto y faltantes o sobrantes.
6. **Cobranzas:** los clientes de contado pagan en la entrega; los de cuenta corriente, según su vencimiento y su comportamiento de pago.
7. **Compras:** cada proveedor recibe pedidos en sus días fijos según la rotación y el stock; la mercadería llega días después con su remito, y los pagos se hacen al plazo acordado.

A fin de cada mes se registran ajustes de inventario y se calculan las comisiones de los vendedores.

### 4.4 Precios e inflación

Los precios siguen el **IPC mensual del INDEC** de 2024 y 2025. Cada proveedor actualiza su lista cada 26
a 58 días, por lo que los precios suben en escalones, como en la realidad. La tabla del IPC se entrega
junto al dataset para poder deflactar.

### 4.5 Volumen y estacionalidad

- **Contexto de consumo:** el volumen sigue la caída del consumo masivo del primer semestre de 2024 y la recuperación gradual posterior.
- **Estacionalidad por categoría:** bebidas en verano, yerba y almacén en invierno, golosinas en la vuelta a clases y fiestas en diciembre.
- **Patrones de calendario:** menos actividad los lunes y sábados, más compra a principios de mes y días de lluvia con menos visitas y más rechazos.
- **Variación mensual:** meses donde caen los pedidos pero sube el ticket, y al revés.

Además, se incluyeron **eventos de negocio** (cambios de personal, de clientes, de proveedores y de
condiciones comerciales) que el análisis puede descubrir. El detalle de cada evento se guarda aparte y no
forma parte de este repositorio, para no condicionar el análisis.

### 4.6 Integración del mes real

Febrero 2024 en Corrientes usa los pedidos reales del ERP: sus clientes, productos, cantidades, precios,
bonificaciones y rechazos. Como el mes real solo tenía bebidas, a esos mismos pedidos se les sumaron
líneas de las otras categorías, para que el mes empalme con el resto sin un salto.

## 5. Datos sucios a propósito

Sobre los datos generados se aplicó una capa de suciedad realista. Unos 780.000 registros afectados, con
errores de estos tipos:

- duplicados (clientes, productos, pedidos, líneas, comprobantes, cobranzas);
- registros de prueba;
- nulos;
- textos inconsistentes (mayúsculas, espacios, abreviaturas, encoding roto);
- formatos de fecha y de número mezclados;
- valores imposibles y outliers;
- referencias huérfanas;
- totales que no cierran.

Además, la suciedad no es pareja en el tiempo: hay cambios de criterio de carga, como pasa cuando se
actualiza un sistema. Todos los errores inyectados quedaron registrados fila por fila en un archivo
privado, que se usa al final para verificar la limpieza.

Para que existan errores de formato, en `pedido`, `pedido_detalle`, `comprobante` y `cobranza` las fechas y
los montos se guardan como texto. Las otras tablas mantienen sus tipos.

## 6. Formato de entrega

| Archivo | Contenido |
| --- | --- |
| `ddl/ddl_sucio.sql` | Schema `sucio`: el modelo sin claves foráneas, UNIQUE, CHECK ni NOT NULL; solo claves primarias |
| `ddl/ddl_estricto.sql` | Schema `limpio`: el modelo completo con todas las restricciones y dos vistas; sirve de control de calidad |
| `dml/*.sql.gz` | Los datos en bloques `COPY`, partidos en maestros y un archivo por trimestre, comprimidos (ninguno pasa los 12 MB) |
| `cargar.sh` | Carga completa en orden; tarda menos de un minuto |
| `extras/ipc_indec_2024_2025.csv` | IPC mensual del INDEC |

El dataset no se versiona en Git: se guarda en un bucket privado de S3 y la carga lo descarga desde ahí.

## 7. Validaciones realizadas

- **Carga completa** del schema `sucio` en PostgreSQL 16 desde cero. La RDS del proyecto usa PostgreSQL 18; el dataset no usa nada que cambie entre versiones (la columna calculada de `liquidacion` está declarada como `STORED`).
- **Datos sin ensuciar contra el DDL estricto:** entran completos, con todas las claves foráneas, CHECK y UNIQUE. La única excepción son 356 líneas del mes real con cantidad negativa, que ya venían así en la exportación del ERP.
- **Continuidad:** febrero (real) empalma con enero y marzo (simulados) en pedidos, ticket y líneas por pedido.
- **Coherencia:** estacionalidad e inflación revisadas por categoría y por mes, y la liquidación cierra en todas las cargas.

## 8. Volumen final

| Tabla | Filas |
| --- | ---: |
| pedido_detalle | 1.521.419 |
| movimiento_stock | 1.339.656 |
| carga_detalle | 1.097.933 |
| visita | 438.950 |
| registro_gps | 351.226 |
| comprobante | 288.941 |
| pedido | 243.860 |
| cobranza / imputacion_cobranza | 226.285 |
| precio_producto | 138.488 |
| Resto (38 tablas) | ~ 650.000 |
| **Total** | **~ 6,5 millones** |

## 9. Herramientas

- **Python** (pandas, numpy, pyxlsb, pyarrow) para leer el Excel real, simular y exportar.
- **PostgreSQL 16** para validar las cargas.
- **dbdiagram.io** para el DER.
- **Asistencia de IA** para diseñar el modelo y escribir el simulador.
