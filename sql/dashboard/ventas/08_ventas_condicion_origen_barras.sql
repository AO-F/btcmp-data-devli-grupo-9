-- KPI: 08 · Venta neta real por condición de venta y por origen
-- Pregunta de negocio: ¿Cómo se vende (contado o cuenta corriente) y por qué canal llega el pedido?
-- Visualización: Barras apiladas por mes (una serie por condición o por origen).
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> NO se conecta (el gráfico ya separa por condición)
--   origen     -> NO se conecta (el gráfico ya separa por origen)
-- Origen normalizado a preventa | whatsapp | telefono | oficina | sin_dato.

SELECT
  dim_fecha.primer_dia_mes  AS mes,
  fact_pedidos.condicion_venta,
  fact_pedidos.origen,
  SUM(fact_pedidos.venta_neta_real) AS venta_neta_real
FROM dw.fact_pedidos
JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
GROUP BY dim_fecha.primer_dia_mes, fact_pedidos.condicion_venta, fact_pedidos.origen
ORDER BY dim_fecha.primer_dia_mes, fact_pedidos.condicion_venta, fact_pedidos.origen
;
