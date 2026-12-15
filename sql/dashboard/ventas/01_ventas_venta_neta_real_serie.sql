-- KPI: 01 · Venta neta real (serie mensual)
-- Pregunta de negocio: ¿Cómo evolucionó la venta real mes a mes?
-- Visualización: Línea mensual, con la venta nominal como segunda serie al lado.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen

SELECT
  dim_fecha.primer_dia_mes                       AS mes,
  SUM(fact_pedidos.venta_neta_real)                AS venta_neta_real,
  SUM(fact_pedidos.venta_neta_nominal)             AS venta_neta_nominal
FROM dw.fact_pedidos
JOIN dw.dim_fecha        ON dim_fecha.fecha = fact_pedidos.fecha
JOIN dw.dim_territorio   ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY dim_fecha.primer_dia_mes
ORDER BY dim_fecha.primer_dia_mes
;
