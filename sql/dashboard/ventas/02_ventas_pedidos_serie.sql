-- KPI: 02 · Pedidos (serie mensual)
-- Pregunta de negocio: ¿Cómo cambia la cantidad de compras mes a mes?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen

SELECT
  d.primer_dia_mes AS mes,
  COUNT(*)         AS pedidos_entregados
FROM dw.fact_pedidos fp
JOIN dw.dim_fecha d      ON d.fecha = fp.fecha
JOIN dw.dim_territorio t ON t.zona_id = fp.zona_id
WHERE fp.es_entregado
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY d.primer_dia_mes
ORDER BY d.primer_dia_mes
;
