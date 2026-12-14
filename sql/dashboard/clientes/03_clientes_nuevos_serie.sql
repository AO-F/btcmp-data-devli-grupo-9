-- KPI 3: Clientes nuevos (pestaña Clientes, principal)
-- Pregunta: ¿cuántos clientes se suman a la cartera cada mes?
-- Fórmula (decisión del equipo): clientes cuya fecha de alta cae en el mes.
--   - Se usa la fecha de alta y no la primera compra: los datos empiezan en enero de 2024, así que
--     la "primera compra" de un cliente viejo es solo la primera que vemos, no la primera real.
--     Con la fecha de alta, un cliente de 2019 nunca aparece como nuevo y se ven los 24 meses.
--   - Cuenta todas las altas, hayan comprado o no.
--   - Los clientes sin fecha de alta no se cuentan.
-- Fuente: dw.fact_cartera_mensual (una fila por mes x cliente), dw.dim_cliente (fecha_alta),
--         dw.dim_territorio. Cada cliente cae una sola vez: en la fila del mes de su alta.
--
-- Visualización en Metabase: "Bar", eje X = mes.
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

select fact_cartera_mensual.mes_fecha                                          as mes,
       count(*) filter (
         where date_trunc('month', dim_cliente.fecha_alta)::date
             = fact_cartera_mensual.mes_fecha)                                 as clientes_nuevos
from dw.fact_cartera_mensual
join dw.dim_cliente    on dim_cliente.cliente_id = fact_cartera_mensual.cliente_id
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by fact_cartera_mensual.mes_fecha
order by fact_cartera_mensual.mes_fecha;
