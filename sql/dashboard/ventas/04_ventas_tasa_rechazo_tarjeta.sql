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
  SUM(fp.importe_rechazado_real)  / NULLIF(SUM(fp.importe_despachado_real), 0) AS tasa_rechazo
FROM dw.fact_pedidos fp
JOIN dw.dim_territorio t ON t.zona_id = fp.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
;
