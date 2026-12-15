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
  dim_fecha.primer_dia_mes AS mes,
  SUM(fact_pedidos.venta_neta_real) / NULLIF(COUNT(*), 0) AS drop_size_real
FROM dw.fact_pedidos
JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE fact_pedidos.cuenta_para_drop_size
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY dim_fecha.primer_dia_mes
ORDER BY dim_fecha.primer_dia_mes
;
