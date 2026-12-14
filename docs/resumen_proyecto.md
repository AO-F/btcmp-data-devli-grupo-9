# Resumen Paso a Paso del Proyecto (Fuente para el README)

> Bitácora breve de qué se hizo en cada fase y por qué, usada como fuente para mantener actualizado el `README.md` principal con nivel de detalle moderado (según Fase 12 del plan).

## 0. Base transaccional (`sucio`) — hecho
- **Qué es:** la base de **Distribudata**, una distribuidora mayorista ficticia del NEA con sucursales en Corrientes y Resistencia; cubre enero 2024 a diciembre 2025.
- **Origen:** el modelo sale del relevamiento funcional de una distribuidora real que usa un ERP comercial (se mantiene anónima). Febrero 2024 son ventas reales de ese ERP; el resto se simuló con un generador en Python, con asistencia de IA. Detalle en [`creacion_dataset.md`](creacion_dataset.md).
- **Tamaño:** 47 tablas en cuatro áreas (maestros, comercial, logística y stock, financiero) y unos 6,5 millones de filas.
- **Relaciones N:N:** pedido ↔ producto (`pedido_detalle`), cobranza ↔ comprobante (`imputacion_cobranza`), carga ↔ producto, compra ↔ producto.
- **Realismo:** los precios siguen la inflación mensual del INDEC; el volumen sigue el consumo masivo de 2024–2025 y la estacionalidad de cada categoría.
- **Datos sucios a propósito:** duplicados, nulos, formatos mezclados, huérfanos y valores imposibles, para practicar la limpieza.

## 1. Infraestructura en AWS y Carga Inicial (`sucio`)
- *(Completar al cerrar Fases 0–4)*
- **Zona horaria:** las fechas con hora del dataset vienen sin zona y son hora argentina. La RDS usa UTC por defecto, así que la primera carga las dejó corridas 3 horas (se detectó al ver visitas entre las 5 y las 9 de la mañana). `scripts/cargar_dataset.sh` ahora fija la zona `America/Argentina/Buenos_Aires` para la carga y como predeterminada de la base, y `sucio` se vuelve a cargar.

## 2. Perfilado y Limpieza de Datos (`sucio` → `limpio`) — en curso
- **Base común de código:** `src/db.py` arma la conexión desde el `.env`, lee tablas grandes por bloques, escribe en `limpio` con `COPY`, vacía `limpio` y `auditoria` para re-ejecuciones idempotentes y provee `simulacro_transaccional()` (`ROLLBACK` garantizado para pruebas `--dry-run`). `src/utils.py` convierte montos y fechas escritos como texto (incluido `DDMMYYYY`), normaliza texto y arma las filas de `auditoria.descartes`.
- **Perfilado:** `src/perfilado.py` saca una ficha de cada columna de las 47 tablas de `sucio` (nulos, vacíos, valores distintos, mínimo y máximo, valores más frecuentes y "formas" del texto) y compara los datos con las reglas de `limpio`: obligatorios, únicos, valores permitidos y referencias a otras tablas. Toda la cuenta la hace la base, así que entra en la EC2 de 2 GB. Escribe `reportes/perfilado.md`.
- **Maestros comerciales y de sistema (`src/limpieza/maestros_comerciales.py`):** limpia las 14 tablas del bloque 1. Descarta los 3 clientes de prueba (`4231`, `4232`, `4233`), unifica las 85 copias de clientes (`codigo + 900.000`) en `auditoria.mapa_duplicados` (`entidad = 'cliente'`), normaliza `condicion_venta` y reconstruye zonas y vendedores faltantes.
- **Productos, catálogo y compras (`src/limpieza/productos_compras.py` + 12 submódulos):** carga las 12 tablas del bloque 2 en orden de claves foráneas, escribe los mapas de `familia_producto`, `marca` y `producto` en `auditoria.mapa_duplicados`, y agrega el producto comodín `DESCONOCIDO` (`activo = false`) para no perder renglones de venta con `producto_id` huérfano.
- **Logística y stock (`src/limpieza/logistica.py`):** limpia las 7 tablas operativas (`reparto`, `carga`, `carga_detalle`, `descarga`, `descarga_detalle`, `stock` y `movimiento_stock`), procesando por bloques las tablas de más de un millón de filas, normalizando `movimiento_stock.tipo` y remapeando productos duplicados.
- **Preventa y pedidos (`src/limpieza/preventa_pedidos.py`):** visita, registro_gps, pedido, pedido_detalle y autorizaciones. Las reglas salen de investigar cada problema con consultas y se apoyan en controles cruzados: por ejemplo, subtotal = cantidad × precio × (1 − bonificación), que se cumple en el 99,4 % de los renglones sanos y permite reconstruir valores rotos. Decisiones y filas afectadas en `docs/decisiones_limpieza.md`.
- **Financiero y post-entrega (`src/limpieza/financiero.py`):** limpia `liquidacion`, `liquidacion_detalle`, `gasto`, `comprobante`, `cobranza`, `imputacion_cobranza`, `rechazo` y `devolucion`. Normaliza tipos de comprobante (`FCVTA`→`FC`, `DVVTA`→`NC`), repara años corruptos conservando día y mes reales, reconstruye importes basura desde `pedido`, `devolucion`/`rechazo` e `imputacion_cobranza`, y deduplica comprobantes y cobranzas conservando pagos parciales legítimos.
- **Orquestación completa (`src/run_limpieza.py`):** ejecuta los 5 bloques en orden topológico sobre las 47 tablas y verifica al cierre que `sucio - descartes - duplicados (+ comodín) == limpio` cierre con diferencia cero en toda la base.
- **Familias de productos (`familia_producto`):** se identificaron 4 equivalencias aprobadas: 29→32 (YERBAS → YERBA MATE), 30→14 (Galletitas → GALLETITAS), 31→13 (FIDEOS SECOS → FIDEOS) y 33→8 (CERVEZAS → CERVEZA). La transformación reduce las 33 familias originales a 29 canónicas y genera el mapa de equivalencias para `auditoria.mapa_duplicados`. También se definió la clasificación de 10 productos que tenían `familia_id` nulo. Se conservaron las categorías `MULTICATEGORIA` y `SIN AGRUPACIÓN`. La lógica fue validada en Python; la carga en `limpio` queda pendiente.
- **Marcas (`marca`):** se identificó una equivalencia por diferencia de mayúsculas: 111 (`Marolio`) → 64 (`MAROLIO`). Se conserva el ID 64, reduciendo las 114 marcas originales a 113 canónicas. La transformación genera el mapa de equivalencias para `auditoria.mapa_duplicados` y fue validada en Python. La carga en `limpio` queda pendiente.
- **Productos (`producto`):** se corrigieron 10 pesos negativos convirtiéndolos a valores positivos y se reconstruyeron las unidades por bulto de 4 registros a partir de sus descripciones. Se asignaron las familias previamente aprobadas a 10 productos que no tenían clasificación. Se unificaron 6 pares duplicados, conservando los IDs canónicos 217, 363, 515, 875, 893 y 967, y generando sus equivalencias para `auditoria.mapa_duplicados`. La transformación fue validada en Python: 996 productos originales → 990 canónicos. La carga en `limpio` queda pendiente.
- **bonificacion:** limpieza implementada y validada. Se conservaron los 1.439 registros, incluidos los valores nulos opcionales. Sin vigencias invertidas ni remapeos de productos necesarios.
- **deposito:** limpieza implementada y validada. Se conservaron los dos depósitos originales y sus referencias a sucursales, ambas válidas.
- **compra:** limpieza implementada y validada. Se conservaron los 5.173 registros. Todos los proveedores existen, todas las compras tienen detalles y los importes de cabecera coinciden con la suma de sus detalles.
- **compra_detalle:** limpieza implementada y validada. Se conservaron los 125.047 registros, sin descartes ni correcciones. Se incorporó el remapeo de productos mediante el mapa de equivalencias.
- **remito_ingreso:** limpieza implementada y validada. Se conservaron los 5.137 registros. Todas las referencias son válidas y no se detectaron inconsistencias entre proveedores, compras y fechas.
- **remito_detalle:** limpieza implementada y validada. Se conservaron los 121.973 registros. Sin referencias inexistentes ni cantidades inválidas; no fueron necesarios remapeos de productos.
- **pago_proveedor:** limpieza implementada y validada. Se conservaron los 5.801 registros. Todas las referencias son válidas, los importes son positivos y no se detectaron inconsistencias entre pagos y compras.
- **proveedor:** limpieza implementada y validada. Se conservaron los 26 registros. Sin duplicados ni inconsistencias en códigos, razones sociales, CUIT o plazos de pago.
- **precio_producto:** limpieza implementada y validada. Se conservaron los 138.488 registros, se remapearon las referencias a productos y se validó la unicidad de las claves. Se conservaron las 7.920 vigencias finales nulas.

## 3. Construcción del Modelo Estrella (`limpio` → `dw`)
- *(Completar al cerrar Fase 9)*

## 4. Publicación de Metabase y Diseño del Dashboard
- *(Completar al cerrar Fase 10)*

