-- KPI: 3. Cobertura de cartera — principal
-- Pregunta de negocio: ¿los vendedores visitan a todos los clientes que tienen asignados?
-- Visualización: número grande en porcentaje.
-- Fórmula: clientes activos visitados por su vendedor asignado / clientes activos asignados.
--   Sale de la tabla mensual (cliente x mes). Con varios meses filtrados da el promedio
--   ponderado de la cobertura mensual: suma de visitados / suma de asignados.
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha (primer día del mes: conviene un filtro
--                   de tipo "mes y año" o un rango que incluya el día 1 de cada mes)
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   {{vendedor}} -> dw.dim_vendedor.vendedor (vendedor asignado)
-- Límite: la cartera asignada es la actual; la base no guarda la historia de asignaciones.
-- Excluye a los vendedores sin ninguna visita en la base (VENTA MOSTRADOR y RESIDENTES): no hacen
--   preventa. Tienen clientes asignados que nunca se visitan y aparecían con cobertura 0 %, y RESIDENTES
--   tiene un solo pedido de $ 11,5 millones que aplastaba la escala del gráfico de dispersión.
select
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
  [[and {{vendedor}}]];
