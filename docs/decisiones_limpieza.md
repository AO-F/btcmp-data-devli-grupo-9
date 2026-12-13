# Registro de Decisiones de Limpieza (`sucio` → `limpio`)

> Cada problema detectado en `reportes/perfilado.md` se documenta acá con su nivel (**Nivel 1**: indispensable para Etapa 1 / rompe DDL estricto o mueve un KPI; **Nivel 2**: cosmético para Etapa 2), la regla aplicada y la cantidad de filas afectadas.

| Tabla | Columna / Regla | Nivel | Problema detectado | Decisión aplicada | Filas afectadas / Destino |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `familia_producto` | `descripcion`, equivalencias y familias nulas en productos | 1 | 4 familias duplicadas por diferencias de denominación; 10 productos sin familia asignada | Conservar IDs canónicos 8, 13, 14 y 32; unificar 29→32, 30→14, 31→13 y 33→8. Clasificar los 10 productos según las decisiones aprobadas. | 4 familias unificadas; 10 productos clasificados; 33 familias originales → 29 canónicas. Equivalencias destinadas a `auditoria.mapa_duplicados`. |
| `marca` | `descripcion` y equivalencias por normalización | 1 | 1 duplicado: ID 111 (`Marolio`) coincide con ID 64 (`MAROLIO`) al normalizar mayúsculas | Conservar ID 64 y unificar 111→64. Registrar la equivalencia en `auditoria.mapa_duplicados`. | 114 marcas originales → 113 canónicas. Transformación validada en Python; carga en `limpio` pendiente. |
| `cliente` | `condicion_venta`, duplicados | 1 | *(Completar)* | Unificar catálogo y reasignar duplicados | *(Completar)* |
| `producto` | `unidades_por_bulto`, duplicados | 1 | *(Completar)* | Reconstruir unidades > 0 y fusionar duplicados | *(Completar)* |
| `pedido` | `fecha_hora`, importes, `estado` | 1 | *(Completar)* | Parsear multi-formato, normalizar estados y conciliar con detalle | *(Completar)* |
| `pedido_detalle` | `unidad_medida`, `cantidad`, `subtotal` | 1 | *(Completar)* | Normalizar unidad, recalcular `cantidad_unidades` y auditar descartes | *(Completar)* |

