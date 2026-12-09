# Registro de Decisiones de Limpieza (`sucio` → `limpio`)

> Cada problema detectado en `reportes/perfilado.md` se documenta acá con su nivel (**Nivel 1**: indispensable para Etapa 1 / rompe DDL estricto o mueve un KPI; **Nivel 2**: cosmético para Etapa 2), la regla aplicada y la cantidad de filas afectadas.

| Tabla | Columna / Regla | Nivel | Problema detectado | Decisión aplicada | Filas afectadas / Destino |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `familia_producto` | `descripcion` | 1 | *(Completar al correr perfilado)* | Normalizar mayúsculas y fusionar en `auditoria.mapa_duplicados` | *(Completar)* |
| `marca` | `descripcion` | 1 | *(Completar)* | Normalizar mayúsculas y fusionar en `auditoria.mapa_duplicados` | *(Completar)* |
| `cliente` | `condicion_venta`, duplicados | 1 | *(Completar)* | Unificar catálogo y reasignar duplicados | *(Completar)* |
| `producto` | `unidades_por_bulto`, duplicados | 1 | *(Completar)* | Reconstruir unidades > 0 y fusionar duplicados | *(Completar)* |
| `pedido` | `fecha_hora`, importes, `estado` | 1 | *(Completar)* | Parsear multi-formato, normalizar estados y conciliar con detalle | *(Completar)* |
| `pedido_detalle` | `unidad_medida`, `cantidad`, `subtotal` | 1 | *(Completar)* | Normalizar unidad, recalcular `cantidad_unidades` y auditar descartes | *(Completar)* |

