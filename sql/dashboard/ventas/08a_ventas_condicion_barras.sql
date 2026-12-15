-- KPI: 08a · Venta neta real por condición de venta
-- Pregunta de negocio: ¿Cómo se vende: contado o cuenta corriente?
-- Visualización: barras apiladas por mes, una serie por condición (contado o cuenta corriente).
--   Va separada de la otra mitad del KPI 08 porque un gráfico apilado admite una sola serie.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> NO se conecta (documento de KPIs)
--   origen     -> NO se conecta (documento de KPIs)

SELECT
  dim_fecha.primer_dia_mes          AS mes,
  fact_pedidos.condicion_venta,
  SUM(fact_pedidos.venta_neta_real) AS venta_neta_real
FROM dw.fact_pedidos
JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE fact_pedidos.es_entregado
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
GROUP BY dim_fecha.primer_dia_mes, fact_pedidos.condicion_venta
ORDER BY dim_fecha.primer_dia_mes, fact_pedidos.condicion_venta
;
