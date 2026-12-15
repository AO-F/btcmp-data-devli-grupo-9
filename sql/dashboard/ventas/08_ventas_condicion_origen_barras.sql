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
  d.primer_dia_mes  AS mes,
  fp.condicion_venta,
  fp.origen,
  SUM(fp.venta_neta_real) AS venta_neta_real
FROM dw.fact_pedidos fp
JOIN dw.dim_fecha d      ON d.fecha = fp.fecha
JOIN dw.dim_territorio t ON t.zona_id = fp.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
GROUP BY d.primer_dia_mes, fp.condicion_venta, fp.origen
ORDER BY d.primer_dia_mes, fp.condicion_venta, fp.origen
;
