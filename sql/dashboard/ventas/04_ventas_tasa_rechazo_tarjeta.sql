-- KPI: 04 · Tasa de rechazo (tarjeta)
-- Pregunta de negocio: ¿Qué parte de lo despachado vuelve, en plata real?
-- Visualización: Número grande (tarjeta).
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Fórmula: importe rechazado real (parcial + total) / importe despachado real (entregados + rechazados).

SELECT
  SUM(fact_pedidos.importe_rechazado_real)  / NULLIF(SUM(fact_pedidos.importe_despachado_real), 0) AS tasa_rechazo
FROM dw.fact_pedidos
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
;
