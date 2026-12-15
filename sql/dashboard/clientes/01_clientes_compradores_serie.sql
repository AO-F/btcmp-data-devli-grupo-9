-- KPI 1: Clientes compradores (pestaña Clientes, principal)
-- Pregunta: ¿cuántos clientes distintos compran de verdad cada mes?
-- Fórmula: clientes distintos con al menos un pedido entregado en el mes.
--          Incluye pedidos sin cargo (Decisión #4: cuentan como pedidos).
-- Fuente: dw.fact_cartera_mensual (grano: mes x cliente), dw.dim_territorio.
--
-- Visualización en Metabase:
--   - Número grande con variación: "Trend" (toma el último mes y lo compara con el anterior).
--   - Evolución: la misma pregunta como "Line", eje X = mes.
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

select fact_cartera_mensual.mes_fecha                              as mes,
       count(*) filter (where fact_cartera_mensual.compro_en_mes)  as clientes_compradores
from dw.fact_cartera_mensual
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by fact_cartera_mensual.mes_fecha
order by fact_cartera_mensual.mes_fecha;
