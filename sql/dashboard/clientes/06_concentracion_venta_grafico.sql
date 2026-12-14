-- KPI 6: Concentración de la venta, Pareto (pestaña Clientes) - curva acumulada
-- Pregunta: ¿cuánto depende el negocio de pocos clientes grandes?
-- Cada fila es un cliente, ordenados de mayor a menor venta real:
--   pct_clientes_acumulado = qué parte de los clientes llevo contados (eje X)
--   pct_venta_acumulada    = qué parte de la venta hacen esos clientes (eje Y)
-- Se lee así: en X = 0,2, el Y es el mismo número que la tarjeta 06_concentracion_venta_tarjeta.
-- Fuente: dw.fact_cartera_mensual (venta_neta_real), dw.dim_territorio.
--
-- Visualización en Metabase: "Line", eje X = pct_clientes_acumulado, eje Y = pct_venta_acumulada,
-- los dos con formato porcentaje (la consulta devuelve 0 a 1).
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

with venta_por_cliente as (
    select fact_cartera_mensual.cliente_id,
           sum(fact_cartera_mensual.venta_neta_real) as venta_real
    from dw.fact_cartera_mensual
    join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
    where 1 = 1
      [[and {{periodo}}]]
      [[and {{sucursal}}]]
      [[and {{zona}}]]
    group by fact_cartera_mensual.cliente_id
    having sum(fact_cartera_mensual.venta_neta_real) > 0
)
select round(
         row_number() over (order by venta_real desc, cliente_id)::numeric
         / count(*) over (),
         4) as pct_clientes_acumulado,
       round(
         sum(venta_real) over (order by venta_real desc, cliente_id)
         / sum(venta_real) over (),
         4) as pct_venta_acumulada
from venta_por_cliente
order by pct_clientes_acumulado;
