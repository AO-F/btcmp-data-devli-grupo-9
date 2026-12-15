-- KPI: 05 · Unidades vendidas (serie mensual)
-- Pregunta de negocio: ¿Cuánto volumen físico se vendió, sin efecto de precios?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_ventas_detalle.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> no se conecta (la condición vive en fact_pedidos, no en el detalle)
--   origen     -> no se conecta (el origen vive en fact_pedidos, no en el detalle)
-- Nota: el detalle ya descuenta los rechazos parciales (prorrateados por renglón en el dw), así que
--   cuadra con las demás tarjetas. Pero los filtros Condición y Origen no la afectan: aclararlo en la tarjeta.

SELECT
  dim_fecha.primer_dia_mes                    AS mes,
  SUM(fact_ventas_detalle.cantidad_unidades)           AS unidades_vendidas
FROM dw.fact_ventas_detalle
JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_ventas_detalle.fecha
JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_ventas_detalle.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
GROUP BY dim_fecha.primer_dia_mes
ORDER BY dim_fecha.primer_dia_mes
;
