-- KPI 6: Concentración de la venta, Pareto (pestaña Clientes) - número
-- Pregunta: ¿cuánto depende el negocio de pocos clientes grandes?
-- Fórmula: % de la venta real del período que hace el 20 % de clientes que más compran.
--   - Se consideran los clientes con venta en el período (venta real > 0).
--   - "20 %" = los primeros ceil(20 % de esos clientes), ordenados por venta real.
-- Fuente: dw.fact_cartera_mensual (venta_neta_real), dw.dim_territorio.
--   La venta real se puede sumar entre meses: cada mes ya está en pesos de dic-2025.
--
-- Visualización en Metabase: "Number", formato porcentaje (la consulta devuelve 0 a 1).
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
ranking as (
    select venta_real,
           row_number() over (order by venta_real desc) as puesto,
           count(*) over ()                              as total_clientes
    from venta_por_cliente
)
select round(
         sum(venta_real) filter (where puesto <= ceil(total_clientes * 0.2))
         / nullif(sum(venta_real), 0),
         4) as pct_venta_top20_clientes
from ranking;
