# Pestaña Clientes: decisiones

Decisiones tomadas al armar las consultas de esta carpeta, sobre el modelo de la propuesta 2.

| # | Tema | Decisión | Archivo |
| --- | --- | --- | --- |
| 1 | Clientes nuevos | Nuevo = **fecha de alta en el mes**, no la primera compra. Los datos empiezan en enero de 2024: la "primera compra" de un cliente viejo es solo la primera que vemos. Cuenta todas las altas, hayan comprado o no. | `03` |
| 2 | Cliente activo | Hoy `es_activo_cartera` repite el estado actual en los 24 meses. **Se corrige en el script que llena `fact_cartera_mensual`**: el cliente tiene filas solo desde el mes de su alta, y en cada mes está en cartera si está activo hoy o si compró o fue visitado en ese mes o en los 3 anteriores. Es la misma ventana de 3 meses que "cliente perdido", así que un perdido sigue contando en la cartera los meses en que figura como perdido. Las consultas no cambian. | `02` (y cobertura en Vendedores) |
| 3 | Clientes perdidos | Se muestran desde **abril de 2024**: antes no hay 3 meses anteriores para aplicar la regla. | `04` |
| 4 | Concentración (Pareto) | El 20 % se calcula sobre los clientes **con venta en el período**, no sobre toda la cartera. | `06` |
| 5 | Curva de Pareto | La consulta devuelve 100 puntos (uno por cada 1 % de clientes) en lugar de una fila por cliente. Metabase corta en 2.000 filas y, con más clientes compradores, la curva quedaba cortada cerca del 47 %. | `06` (gráfico) |

## Convenciones

- **Porcentajes:** las consultas devuelven valores de 0 a 1. En Metabase se les pone formato de porcentaje.
- **Tablas sin alias:** los field filters de Metabase usan el nombre completo de la tabla; con alias, fallan.
- **Filtros opcionales** con `[[and {{filtro}}]]`. Para probar en `psql`, borrar esas líneas.

## Pendiente

- Ninguna consulta se probó todavía: falta construir el `dw`.
