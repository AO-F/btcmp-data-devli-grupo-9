-- KPI: 07 · Venta neta real por sucursal
-- Pregunta de negocio: ¿Dónde se vende más?
-- Visualización: Barras por sucursal. El gráfico ya separa por sucursal, por eso el filtro Sucursal no se conecta.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
--   sucursal   -> NO se conecta (el gráfico ya agrupa por sucursal)

SELECT
  dim_territorio.sucursal,
  SUM(fact_pedidos.venta_neta_real) AS venta_neta_real
FROM dw.fact_pedidos
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{condicion}}]]
  [[AND {{origen}}]]
GROUP BY dim_territorio.sucursal
ORDER BY venta_neta_real DESC
;
