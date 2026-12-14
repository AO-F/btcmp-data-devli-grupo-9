-- KPI: 1. Venta real por vendedor
-- Pregunta de negocio: ¿qué vendedores generan más venta, en pesos de dic-2025?
-- Visualización: barras horizontales ordenadas de mayor a menor (ranking).
-- Venta = pedidos entregados menos rechazos parciales; vendedor atribuido (decisiones 1 y 6).
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_pedidos.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   Vendedor: no se conecta (con un solo vendedor el ranking pierde sentido).
select
    dim_vendedor.vendedor,
    sum(fact_pedidos.venta_neta_real) as venta_neta_real
from dw.fact_pedidos
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_pedidos.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_pedidos.zona_id
where fact_pedidos.es_entregado
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by dim_vendedor.vendedor
order by venta_neta_real desc;
