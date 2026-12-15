-- KPI: 7. Motivos de no compra
-- Pregunta de negocio: ¿por qué no compran los clientes visitados?
-- Visualización: barras horizontales ordenadas de mayor a menor.
-- Fórmula: visitas sin compra, por motivo, y su peso sobre el total de visitas sin compra.
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_visitas.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor
select
    coalesce(fact_visitas.motivo_no_compra, 'sin motivo') as motivo_no_compra,
    count(*) as visitas_sin_compra,
    round(count(*)::numeric / sum(count(*)) over (), 4) as pct
from dw.fact_visitas
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_visitas.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_visitas.zona_id
where not fact_visitas.genero_compra
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]]
group by 1
order by visitas_sin_compra desc;
