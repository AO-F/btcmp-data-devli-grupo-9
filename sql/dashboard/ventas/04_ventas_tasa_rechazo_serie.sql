-- KPI: 04 · Tasa de rechazo (serie mensual)
-- Pregunta de negocio: ¿Cómo evoluciona el rechazo mes a mes?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Fórmula: importe rechazado real / importe despachado real, por mes.

SELECT
  dim_fecha.primer_dia_mes AS mes,
  SUM(fact_pedidos.importe_rechazado_real) / NULLIF(SUM(fact_pedidos.importe_despachado_real), 0) AS tasa_rechazo
FROM dw.fact_pedidos
JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY dim_fecha.primer_dia_mes
ORDER BY dim_fecha.primer_dia_mes
;
