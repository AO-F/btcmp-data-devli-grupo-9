# Pestaña Clientes: decisiones

Decisiones tomadas al armar las consultas de esta carpeta, sobre el modelo de la propuesta 2.

| # | Tema | Decisión | Archivo |
| --- | --- | --- | --- |
| 1 | Clientes nuevos | Nuevo = **fecha de alta en el mes**, no la primera compra. Los datos empiezan en enero de 2024: la "primera compra" de un cliente viejo es solo la primera que vemos. Cuenta todas las altas, hayan comprado o no. | `03` |
| 2 | Cliente activo | Hoy `es_activo_cartera` repite el estado actual en los 24 meses (los que se dieron de baja figuran inactivos también en el pasado, y los que se dieron de alta después figuran activos antes de existir). **Se va a corregir en el script que llena `fact_cartera_mensual`**: activo en el mes = ya se había dado de alta y, si hoy está inactivo, todavía no pasó su última compra. Las consultas no cambian. | `02` (y cobertura en Vendedores) |
| 3 | Clientes perdidos | Se muestran desde **abril de 2024**: antes no hay 3 meses anteriores para aplicar la regla. | `04` |
| 4 | Concentración (Pareto) | El 20 % se calcula sobre los clientes **con venta en el período**, no sobre toda la cartera. | `06` |

## Convenciones

- **Porcentajes:** las consultas devuelven valores de 0 a 1. En Metabase se les pone formato de porcentaje.
- **Tablas sin alias:** los field filters de Metabase usan el nombre completo de la tabla; con alias, fallan.
- **Filtros opcionales** con `[[and {{filtro}}]]`. Para probar en `psql`, borrar esas líneas.

## Pendiente

- Cuando se corrija `es_activo_cartera` (punto 2), actualizar el comentario de `02_clientes_activos_serie.sql`.
- Ninguna consulta se probó todavía: falta construir el `dw`.
