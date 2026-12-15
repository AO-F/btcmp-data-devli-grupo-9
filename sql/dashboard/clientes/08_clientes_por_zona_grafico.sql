-- KPI 8: Clientes por zona (pestaña Clientes)
-- Pregunta: ¿dónde está la cartera que compra?
-- Fórmula: clientes compradores y venta real por zona, en el período.
--   - Compradores = clientes distintos con al menos un pedido entregado en el período
--     (count distinct: un cliente que compró varios meses cuenta una vez).
-- Fuente: dw.fact_cartera_mensual, dw.dim_territorio.
--
-- Visualización en Metabase: "Bar", eje X = zona. Las dos medidas tienen escalas muy distintas:
-- mostrar una por gráfico (o elegir la medida en el gráfico), no dos ejes.
--
-- Filtros (field filters de Metabase):
--   {{periodo}}  -> dw.fact_cartera_mensual.mes_fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   Sin filtro de zona: el gráfico ya separa por zona.
--
-- Prueba en psql: borrar las dos líneas [[ ... ]] y correr el resto.

select dim_territorio.sucursal,
       dim_territorio.zona,
       count(distinct fact_cartera_mensual.cliente_id)
         filter (where fact_cartera_mensual.compro_en_mes)    as clientes_compradores,
       round(sum(fact_cartera_mensual.venta_neta_real), 2)    as venta_real
from dw.fact_cartera_mensual
join dw.dim_territorio on dim_territorio.zona_id = fact_cartera_mensual.zona_id
where 1 = 1
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
group by dim_territorio.sucursal, dim_territorio.zona
order by venta_real desc;
