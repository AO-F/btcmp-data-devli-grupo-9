-- KPI: 03 · Drop size real (tarjeta)
-- Pregunta de negocio: ¿Cuánto compra en promedio un cliente por pedido, en pesos reales?
-- Visualización: Número grande (tarjeta).
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Regla: venta real / pedidos, sin los pedidos sin cargo (decisión 4).
-- Por eso el filtro de familia o producto NO se conecta acá (ver tabla de filtros del dashboard).

SELECT
  SUM(fact_pedidos.venta_neta_real) / NULLIF(COUNT(*), 0) AS drop_size_real
FROM dw.fact_pedidos
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE fact_pedidos.cuenta_para_drop_size
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
;
