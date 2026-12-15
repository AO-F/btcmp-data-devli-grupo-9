-- KPI 2: % de clientes activos (pestaña Clientes, principal)
-- Pregunta: ¿qué parte de la cartera compra de verdad cada mes?
-- Fórmula (documento de KPIs): clientes compradores / clientes activos en la cartera.
--   - Activo = marca `activo` de la cartera (dim_cliente.activo, copiada en es_activo_cartera).
--     Es el estado de hoy: no hay historial de bajas, así que el denominador es igual todos los meses.
--   - El numerador cuenta todos los compradores, como dice la fórmula. Si un cliente marcado inactivo
--     compró, suma arriba y no abajo.
-- Fuente: dw.fact_cartera_mensual (grano: mes x cliente), dw.dim_territorio.
--
-- Visualización en Metabase:
--   - Número grande con variación: "Trend".
--   - Evolución: la misma pregunta como "Line", eje X = mes.
--   - Formato de la columna pct_clientes_activos: porcentaje (la consulta devuelve 0 a 1).
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

select fact_cartera_mensual.mes_fecha                                       as mes,
       count(*) filter (where fact_cartera_mensual.compro_en_mes)           as clientes_compradores,
       count(*) filter (where fact_cartera_mensual.es_activo_cartera)       as clientes_activos_cartera,
       round(
         count(*) filter (where fact_cartera_mensual.compro_en_mes)::numeric
         / nullif(count(*) filter (where fact_cartera_mensual.es_activo_cartera), 0),
         4)                                                                 as pct_clientes_activos
from dw.fact_cartera_mensual
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by fact_cartera_mensual.mes_fecha
order by fact_cartera_mensual.mes_fecha;
