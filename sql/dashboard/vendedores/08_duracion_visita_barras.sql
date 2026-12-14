-- KPI: 8. Duración promedio de visita
-- Pregunta de negocio: ¿cuánto tiempo pasa cada vendedor en cada cliente?
-- Visualización: barras por vendedor, en minutos, ordenadas de mayor a menor.
-- Fórmula: promedio de la duración de las visitas, en minutos, por el vendedor que visitó.
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_visitas.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor
select
    dim_vendedor.vendedor,
    round(avg(fact_visitas.duracion_min), 1) as duracion_promedio_min
from dw.fact_visitas
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_visitas.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_visitas.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]]
group by dim_vendedor.vendedor
order by duracion_promedio_min desc;
