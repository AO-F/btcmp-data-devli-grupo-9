-- KPI 5: Frecuencia de compra (pestaña Clientes)
-- Pregunta: ¿cada cuánto compra un cliente?
-- Fórmula: pedidos entregados / clientes compradores, por mes.
--   Incluye pedidos sin cargo (Decisión #4: cuentan como pedidos).
-- Fuente: dw.fact_cartera_mensual (cantidad_pedidos_entregados, compro_en_mes), dw.dim_territorio.
--
-- Visualización en Metabase: "Line", eje X = mes.
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

select fact_cartera_mensual.mes_fecha                                   as mes,
       sum(fact_cartera_mensual.cantidad_pedidos_entregados)            as pedidos_entregados,
       count(*) filter (where fact_cartera_mensual.compro_en_mes)       as clientes_compradores,
       round(
         sum(fact_cartera_mensual.cantidad_pedidos_entregados)::numeric
         / nullif(count(*) filter (where fact_cartera_mensual.compro_en_mes), 0),
         2)                                                             as pedidos_por_cliente
from dw.fact_cartera_mensual
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by fact_cartera_mensual.mes_fecha
order by fact_cartera_mensual.mes_fecha;
