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

## 2. Perfilado y Limpieza de Datos (`sucio` → `limpio`) — en curso
- **Base común de código:** `src/db.py` arma la conexión desde el `.env`, lee tablas grandes por bloques, escribe en `limpio` con `COPY` y vacía `limpio` y `auditoria` para poder correr la limpieza de nuevo desde cero. `src/utils.py` convierte montos y fechas escritos como texto, normaliza texto y arma las filas de `auditoria.descartes`.
- **Perfilado:** `src/perfilado.py` saca una ficha de cada columna de las 47 tablas de `sucio` (nulos, vacíos, valores distintos, mínimo y máximo, valores más frecuentes y "formas" del texto) y compara los datos con las reglas de `limpio`: obligatorios, únicos, valores permitidos y referencias a otras tablas. Toda la cuenta la hace la base, así que entra en la EC2 de 2 GB. Escribe `reportes/perfilado.md`.
- **Limpieza de Preventa y pedidos** (`src/limpieza/preventa_pedidos.py`): visita, registro_gps, pedido, pedido_detalle y autorizaciones. Las reglas salen de investigar cada problema con consultas y se apoyan en controles cruzados: por ejemplo, subtotal = cantidad × precio × (1 − bonificación), que se cumple en el 99,4 % de los renglones sanos y permite reconstruir valores rotos. Decisiones y filas afectadas en `docs/decisiones_limpieza.md`.
- *(Completar con los hallazgos principales del perfilado y las decisiones de limpieza)*

## 3. Construcción del Modelo Estrella (`limpio` → `dw`)
- *(Completar al cerrar Fase 9)*

## 4. Publicación de Metabase y Diseño del Dashboard
- *(Completar al cerrar Fase 10)*

