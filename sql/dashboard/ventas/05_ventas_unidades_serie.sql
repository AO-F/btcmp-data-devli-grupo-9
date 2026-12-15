-- KPI: 05 · Unidades vendidas (serie mensual)
-- Pregunta de negocio: ¿Cuánto volumen físico se vendió, sin efecto de precios?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Nota: sale de fact_pedidos.cantidad_unidades, que es la suma de los renglones de fact_ventas_detalle
--   (con el rechazo parcial ya prorrateado). Da lo mismo que sumar el detalle, pero así acepta los
--   filtros Condición y Origen, que viven en el pedido.

SELECT
  dim_fecha.primer_dia_mes              AS mes,
  SUM(fact_pedidos.cantidad_unidades)   AS unidades_vendidas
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
