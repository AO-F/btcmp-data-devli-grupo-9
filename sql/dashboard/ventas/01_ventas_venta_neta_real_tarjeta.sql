-- KPI: 01 · Venta neta real (tarjeta)
-- Pregunta de negocio: ¿Cuánto se vendió en pesos reales de dic-2025?
-- Visualización: Número grande (tarjeta).
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Regla: venta = entregados menos rechazos parciales; rechazados totales dan 0 (decisión 1).

SELECT SUM(fact_pedidos.venta_neta_real) AS venta_neta_real
FROM dw.fact_pedidos
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
;
