-- KPI 6: Concentración de la venta, Pareto (pestaña Clientes) - curva acumulada
-- Pregunta: ¿cuánto depende el negocio de pocos clientes grandes?
-- Cada fila es un cliente, ordenados de mayor a menor venta real:
--   pct_clientes_acumulado = qué parte de los clientes llevo contados (eje X)
--   pct_venta_acumulada    = qué parte de la venta hacen esos clientes (eje Y)
-- Se lee así: en X = 0,2, el Y es el mismo número que la tarjeta 06_concentracion_venta_tarjeta.
-- Devuelve 100 puntos (uno por cada 1 % de clientes), no una fila por cliente: Metabase corta los
--   resultados en 2.000 filas y, con más de 2.000 clientes compradores, la curva quedaba cortada a la
--   mitad (llegaba solo hasta el 47 % de los clientes).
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
),
acumulado as (
    select row_number() over (order by venta_real desc, cliente_id)::numeric
             / count(*) over ()                                         as pct_clientes,
           sum(venta_real) over (order by venta_real desc, cliente_id)
             / sum(venta_real) over ()                                  as pct_venta
    from venta_por_cliente
)
select ceil(pct_clientes * 100) / 100     as pct_clientes_acumulado,
       round(max(pct_venta), 4)           as pct_venta_acumulada
from acumulado
group by ceil(pct_clientes * 100)
order by pct_clientes_acumulado;
