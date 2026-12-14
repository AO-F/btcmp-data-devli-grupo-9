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

## 2. Perfilado, Limpieza y Controles de Calidad (`sucio` → `limpio`) — hecho
- **Base común de código:** `src/db.py` arma la conexión desde el `.env`, lee tablas grandes por bloques, escribe en `limpio` con `COPY`, vacía `limpio` y `auditoria` para re-ejecuciones idempotentes y provee `simulacro_transaccional()` (`ROLLBACK` garantizado para pruebas `--dry-run`). `src/utils.py` convierte montos y fechas escritos como texto (incluido `DDMMYYYY`), normaliza texto y arma las filas de `auditoria.descartes`.
- **Perfilado:** `src/perfilado.py` saca una ficha de cada columna de las 47 tablas de `sucio` (nulos, vacíos, valores distintos, mínimo y máximo, valores más frecuentes y "formas" del texto) y compara los datos con las reglas de `limpio`: obligatorios, únicos, valores permitidos y referencias a otras tablas. Toda la cuenta la hace la base, así que entra en la EC2 de 2 GB. Escribe `reportes/perfilado.md`.
- **Maestros comerciales y de sistema (`src/limpieza/maestros_comerciales.py`):** limpia las 14 tablas del bloque 1. Descarta los 3 clientes de prueba (`4231`, `4232`, `4233`), unifica las 85 copias de clientes (`codigo + 900.000`) en `auditoria.mapa_duplicados` (`entidad = 'cliente'`), normaliza `condicion_venta`, reconstruye zonas y vendedores faltantes y aplica higiene Nivel 2 (encoding UTF-8, textos, direcciones, las 4 categorías de `condicion_fiscal`, formato `cuit`, teléfonos a 10 dígitos y reparación de coordenadas).
- **Productos, catálogo y compras (`src/limpieza/productos_compras.py` + 12 submódulos):** carga las 12 tablas del bloque 2 en orden de claves foráneas. Unifica las 4 familias duplicadas (`33 → 29`), las 4 marcas duplicadas (`114 → 110`, reparando encoding y puntuación) y los 6 productos duplicados en `auditoria.mapa_duplicados`; repara pesos negativos y en cero (mediana de equivalentes), reconstruye unidades por bulto, normaliza descripciones y agrega el producto comodín `DESCONOCIDO` (`id = 997`, `activo = false`, `991` filas en `limpio.producto`). Las tablas de precios, bonificaciones, depósitos y compras validan referencias e importes y cargan completas sin descartes.
- **Logística y stock (`src/limpieza/logistica.py`):** limpia las 7 tablas operativas (`reparto`, `carga`, `carga_detalle`, `descarga`, `descarga_detalle`, `stock` y `movimiento_stock`), procesando por bloques las tablas de más de un millón de filas, normalizando `movimiento_stock.tipo` (13.397 filas), pasando retiros en depósito a `vehiculo = NULL` (560 filas) y remapeando productos duplicados.
- **Preventa y pedidos (`src/limpieza/preventa_pedidos.py`):** limpia `registro_gps` (descarta 1.754 puntos en `(0, 0)` y deduplica 1.048 repetidos), `visita` (duraciones negativas y clientes huérfanos), `pedido` (35 de prueba, 244 copias, reparación de años corruptos y `fecha_entrega` invertida desde `reparto`, reconstrucción de importes, clientes y vendedores), `pedido_detalle` (reconstrucción algebraica, corrección de `x100`, anulación de pares `+N/-N` y deduplicación cross-bloque de ~9.044 renglones repetidos validada contra `pedido.importe_neto`) y autorizaciones.
- **Financiero y post-entrega (`src/limpieza/financiero.py`):** limpia `liquidacion`, `liquidacion_detalle`, `gasto`, `comprobante`, `cobranza`, `imputacion_cobranza`, `rechazo` y `devolucion`. Normaliza tipos (`FCVTA`→`FC`, `DVVTA`→`NC`) y motivos de rechazo, repara años corruptos y 261 fechas `MM/DD/AAAA` en `cobranza`, completa `fecha_vencimiento`, reconstruye importes basura desde `pedido`, `devolucion`/`rechazo` e `imputacion_cobranza`, y deduplica 289 comprobantes y 452 cobranzas conservando pagos parciales legítimos.
- **Orquestación y controles (`src/run_limpieza.py` y `src/controles.py`):** `run_limpieza.py` ejecuta los 5 bloques en orden topológico sobre las 47 tablas y verifica diferencia contable cero. `controles.py` audita los invariantes de Fase 8 (conteos contra `auditoria`, venta neta mensual `sucio` vs `limpio`, coherencia cabecera-detalle, ecuación contable de liquidaciones, ausencia de sobreimputaciones, formatos y muestras `20/20/10` para revisión humana) y genera `reportes/controles.md`.

## 3. Construcción del Modelo Estrella (`limpio` → `dw`)
- *(Completar al cerrar Fase 9)*

## 4. Publicación de Metabase y Diseño del Dashboard
- *(Completar al cerrar Fase 10)*

