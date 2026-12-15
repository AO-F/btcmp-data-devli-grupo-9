# Pestaña Vendedores: decisiones

Decisiones tomadas al armar las consultas de esta carpeta, sobre el modelo de la propuesta 2.

| # | Tema | Decisión | Archivo |
| --- | --- | --- | --- |
| 1 | A quién se le cuenta cada cosa | La venta y los pedidos van al **vendedor atribuido** del pedido; las visitas, al **vendedor que visitó** (decisión 6 del documento de KPIs). | `01`, `04`, `06` / `02`, `05`, `07`, `08` |
| 2 | Cobertura de cartera | Visitados por **su vendedor asignado** sobre clientes activos asignados. Si contara cualquier visita, las suplencias podrían llevarla a más del 100 %. La cartera es la **actual**: la base no guarda la historia de asignaciones. | `03` |
| 2b | Cliente activo en cartera | Misma regla que la pestaña Clientes (decisión 2): filas solo desde el mes de alta, y en cada mes está en cartera si está activo hoy o si compró o fue visitado en ese mes o en los 3 anteriores. La aplica el script que llena `fact_cartera_mensual`. | `03` |
| 3 | Cobertura con varios meses | Suma de visitados sobre suma de asignados: es el promedio ponderado de la cobertura de cada mes. | `03` |
| 4 | Gráficos sin filtro de vendedor | El ranking de venta y la dispersión pedidos × ticket comparan vendedores entre sí; con un solo vendedor pierden sentido, así que no se conectan al filtro Vendedor. | `01`, `04` |
| 5 | Ticket promedio (drop size) | Venta neta real sobre pedidos entregados, **sin contar los pedidos sin cargo** (decisión 4). | `04` |
| 6 | Pedidos sin visita | Solo pedidos entregados. La serie se abre por origen del pedido (whatsapp, teléfono, oficina, sin dato). | `06` |
| 7 | Motivos de no compra | Las visitas sin compra que no tienen motivo cargado se muestran como "sin motivo", para que no desaparezcan del total. | `07` |
| 8 | Vendedores sin preventa | Cobertura y dispersión pedidos × ticket excluyen a los vendedores que no tienen ninguna visita en la base (VENTA MOSTRADOR y RESIDENTES). Tienen clientes asignados que nunca se visitan, así que aparecían con 0 % de cobertura, y RESIDENTES tiene un único pedido de $ 11,5 millones que aplastaba la escala de la dispersión. El ranking de venta los mantiene: su venta es real. | `03`, `04` |

## Convenciones

Las mismas que la pestaña Clientes (`sql/dashboard/clientes/decisiones.md`):

- **Porcentajes:** las consultas devuelven valores de 0 a 1. En Metabase se les pone formato de porcentaje.
- **Tablas sin alias:** los field filters de Metabase usan el nombre completo de la tabla; con alias, fallan.
- **Filtros opcionales** con `[[and {{filtro}}]]`. Para probar en `psql`, borrar esas líneas.

## Pendiente

- **Clientes con pedidos antes de su fecha de alta:** en una copia local de `limpio` aparecen pedidos anteriores al
  mes de alta del cliente. Hay que confirmarlo en la RDS y decidir si se corrige `fecha_alta` en la limpieza o se usa
  en el `dw` la fecha más temprana entre el alta y la primera actividad.
- Las consultas se probaron sobre un `dw` de prueba con pocas filas armado a mano según la propuesta 2: corren y dan
  lo esperado, pero falta probarlas contra el `dw` real cuando exista.
