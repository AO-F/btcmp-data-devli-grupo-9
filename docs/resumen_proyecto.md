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

## 2. Perfilado y Limpieza de Datos (`sucio` → `limpio`)
- *(Completar al cerrar Fases 6–8)*

## 3. Construcción del Modelo Estrella (`limpio` → `dw`)
- *(Completar al cerrar Fase 9)*

## 4. Publicación de Metabase y Diseño del Dashboard
- *(Completar al cerrar Fase 10)*

