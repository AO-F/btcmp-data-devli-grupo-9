-- KPI 4: Clientes perdidos (pestaña Clientes, principal)
-- Pregunta: ¿cuántos clientes dejaron de comprar?
-- Fórmula (Decisión #3): compraron en alguno de los 3 meses anteriores y no compraron en este.
-- Fuente: dw.fact_cartera_mensual (es_cliente_perdido_3m), dw.dim_fecha, dw.dim_territorio.
--
-- Por qué funciona con el filtro de período: la marca es_cliente_perdido_3m se calcula al construir
-- el dw mirando los 3 meses anteriores de cada fila. Filtrar un mes no le quita esa información.
--
-- Solo se muestran los meses con la ventana de 3 meses completa (desde abril de 2024,
-- dim_fecha.tiene_ventana_3m_completa). Antes, no hay meses anteriores suficientes y el número
-- saldría más bajo de lo real.
--
-- Visualización en Metabase: "Bar", eje X = mes. Para que las barras vayan hacia abajo, como pide
-- el documento de KPIs, usar la columna clientes_perdidos_negativo.
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--
-- Prueba en psql: borrar las tres líneas [[ ... ]] y correr el resto.

select fact_cartera_mensual.mes_fecha                                        as mes,
       count(*) filter (where fact_cartera_mensual.es_cliente_perdido_3m)    as clientes_perdidos,
       -count(*) filter (where fact_cartera_mensual.es_cliente_perdido_3m)   as clientes_perdidos_negativo
from dw.fact_cartera_mensual
join dw.dim_fecha      on dim_fecha.fecha = fact_cartera_mensual.mes_fecha
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where dim_fecha.tiene_ventana_3m_completa
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by fact_cartera_mensual.mes_fecha
order by fact_cartera_mensual.mes_fecha;
