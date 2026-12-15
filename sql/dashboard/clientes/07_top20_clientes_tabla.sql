-- KPI 7: Top 20 clientes (pestaña Clientes)
-- Pregunta: ¿quiénes son los clientes que más compran?
-- Fórmula: los 20 clientes con más venta real en el período.
-- Fuente: dw.fact_cartera_mensual (venta_neta_real, cantidad_pedidos_entregados),
--         dw.dim_cliente, dw.dim_territorio.
--   La venta real se puede sumar entre meses: cada mes ya está en pesos de dic-2025.
--
-- Visualización en Metabase: "Table".
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

select dim_cliente.codigo,
       dim_cliente.razon_social,
       dim_territorio.zona,
       sum(fact_cartera_mensual.cantidad_pedidos_entregados)   as pedidos_entregados,
       round(sum(fact_cartera_mensual.venta_neta_real), 2)     as venta_real
from dw.fact_cartera_mensual
join dw.dim_cliente    on dim_cliente.cliente_id = fact_cartera_mensual.cliente_id
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by dim_cliente.codigo, dim_cliente.razon_social, dim_territorio.zona
having sum(fact_cartera_mensual.venta_neta_real) > 0
order by venta_real desc
limit 20;
