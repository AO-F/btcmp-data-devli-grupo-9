-- KPI: 6. Pedidos sin visita, por mes y origen
-- Pregunta de negocio: ¿crecen los pedidos que entran sin visita, y por qué canal?
-- Visualización: barras apiladas por mes; una serie por origen (whatsapp, telefono, oficina, sin_dato).
-- Fórmula: cantidad de pedidos entregados sin visita, por mes y origen.
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_pedidos.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor (vendedor atribuido)
select
    date_trunc('month', fact_pedidos.fecha)::date as mes,
    fact_pedidos.origen,
    count(*) as pedidos_sin_visita
from dw.fact_pedidos
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_pedidos.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_pedidos.zona_id
where fact_pedidos.es_entregado
  and not fact_pedidos.tuvo_visita
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]]
group by 1, 2
order by 1, 2;
