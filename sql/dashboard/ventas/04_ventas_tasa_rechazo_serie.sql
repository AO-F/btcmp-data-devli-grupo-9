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
  d.primer_dia_mes AS mes,
  SUM(fp.importe_rechazado_real) / NULLIF(SUM(fp.importe_despachado_real), 0) AS tasa_rechazo
FROM dw.fact_pedidos fp
JOIN dw.dim_fecha d      ON d.fecha = fp.fecha
JOIN dw.dim_territorio t ON t.zona_id = fp.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY d.primer_dia_mes
ORDER BY d.primer_dia_mes
;
