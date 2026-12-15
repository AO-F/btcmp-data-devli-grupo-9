-- KPI: 02 · Pedidos (serie mensual)
-- Pregunta de negocio: ¿Cómo cambia la cantidad de compras mes a mes?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen

SELECT
  dim_fecha.primer_dia_mes AS mes,
  COUNT(*)         AS pedidos_entregados
FROM dw.fact_pedidos
JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE fact_pedidos.es_entregado
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY dim_fecha.primer_dia_mes
ORDER BY dim_fecha.primer_dia_mes
;
