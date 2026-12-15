-- KPI: 02 · Pedidos (tarjeta)
-- Pregunta de negocio: ¿Cuántas compras hubo en el período?
-- Visualización: Número grande (tarjeta).
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Regla: cuenta pedidos entregados. Los pedidos sin cargo cuentan acá (decisión 4).

SELECT COUNT(*) AS pedidos_entregados
FROM dw.fact_pedidos
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE fact_pedidos.es_entregado
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
;
