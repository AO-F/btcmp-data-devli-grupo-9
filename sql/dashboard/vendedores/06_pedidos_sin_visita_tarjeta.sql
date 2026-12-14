-- KPI: 6. Pedidos sin visita
-- Pregunta de negocio: ¿qué parte de la venta entra por fuera de la preventa (WhatsApp, teléfono, oficina)?
-- Visualización: número grande en porcentaje.
-- Fórmula: pedidos entregados sin visita / pedidos entregados.
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_pedidos.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor (vendedor atribuido)
select
    round(count(*) filter (where not fact_pedidos.tuvo_visita)::numeric / nullif(count(*), 0), 4)
        as pedidos_sin_visita_pct
from dw.fact_pedidos
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_pedidos.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_pedidos.zona_id
where fact_pedidos.es_entregado
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]];
