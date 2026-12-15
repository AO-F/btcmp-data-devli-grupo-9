-- KPI: 03 · Drop size real (serie mensual)
-- Pregunta de negocio: ¿Cómo cambia el ticket promedio por pedido mes a mes?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Regla: venta real / pedidos sin cargo excluidos (decisión 4).

SELECT
  d.primer_dia_mes AS mes,
  SUM(fp.venta_neta_real) / NULLIF(COUNT(*), 0) AS drop_size_real
FROM dw.fact_pedidos fp
JOIN dw.dim_fecha d      ON d.fecha = fp.fecha
JOIN dw.dim_territorio t ON t.zona_id = fp.zona_id
WHERE fp.cuenta_para_drop_size
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY d.primer_dia_mes
ORDER BY d.primer_dia_mes
;
