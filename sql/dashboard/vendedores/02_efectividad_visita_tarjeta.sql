-- KPI: 2. Efectividad de visita (hit rate o strike rate) — principal
-- Pregunta de negocio: ¿qué parte de las visitas termina en un pedido?
-- Visualización: número grande en porcentaje.
-- Fórmula: visitas con compra / visitas totales, por el vendedor que visitó (decisión 6).
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_visitas.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor
select
    round(count(*) filter (where fact_visitas.genero_compra)::numeric / nullif(count(*), 0), 4)
        as efectividad_pct
from dw.fact_visitas
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_visitas.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_visitas.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]];
