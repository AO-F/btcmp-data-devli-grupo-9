-- KPI: 5. Visitas por día
-- Pregunta de negocio: ¿cuántos clientes visita cada vendedor en un día de trabajo?
-- Visualización: barras por vendedor, ordenadas de mayor a menor.
-- Fórmula: visitas / días con al menos una visita, por el vendedor que visitó.
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_visitas.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor
select
    dim_vendedor.vendedor,
    count(*) as visitas,
    count(distinct fact_visitas.fecha) as dias_con_visitas,
    round(count(*)::numeric / nullif(count(distinct fact_visitas.fecha), 0), 1) as visitas_por_dia
from dw.fact_visitas
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_visitas.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_visitas.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]]
group by dim_vendedor.vendedor
order by visitas_por_dia desc;
