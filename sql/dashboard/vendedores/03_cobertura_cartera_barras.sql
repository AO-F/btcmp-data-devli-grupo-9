-- KPI: 3. Cobertura de cartera, por vendedor
-- Pregunta de negocio: ¿qué vendedores dejan clientes de su cartera sin visitar?
-- Visualización: barras ordenadas de menor a mayor cobertura (los que hay que mirar, arriba).
-- Fórmula: clientes activos visitados por su vendedor asignado / clientes activos asignados.
--   Con varios meses filtrados: suma de visitados / suma de asignados (promedio ponderado mensual).
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha (primer día del mes)
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor (vendedor asignado)
-- Límite: la cartera asignada es la actual; la base no guarda la historia de asignaciones.
-- Excluye a los vendedores sin ninguna visita en la base (VENTA MOSTRADOR y RESIDENTES): no hacen
--   preventa. Tienen clientes asignados que nunca se visitan y aparecían con cobertura 0 %, y RESIDENTES
--   tiene un solo pedido de $ 11,5 millones que aplastaba la escala del gráfico de dispersión.
select
    dim_vendedor.vendedor,
    count(*) as clientes_mes_asignados,
    count(*) filter (where fact_cartera_mensual.fue_visitado_por_asignado) as clientes_mes_visitados,
    round(count(*) filter (where fact_cartera_mensual.fue_visitado_por_asignado)::numeric
          / nullif(count(*), 0), 4) as cobertura_pct
from dw.fact_cartera_mensual
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_cartera_mensual.vendedor_asignado_id
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where fact_cartera_mensual.es_activo_cartera
  and exists (select 1 from dw.fact_visitas where fact_visitas.vendedor_id = dim_vendedor.vendedor_id)
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
  [[and {{vendedor}}]]
group by dim_vendedor.vendedor
order by cobertura_pct asc;
