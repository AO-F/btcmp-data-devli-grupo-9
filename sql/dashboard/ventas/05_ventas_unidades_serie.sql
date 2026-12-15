-- KPI: 05 · Unidades vendidas (serie mensual)
-- Pregunta de negocio: ¿Cuánto volumen físico se vendió, sin efecto de precios?
-- Visualización: Línea mensual.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_ventas_detalle.fecha
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> no se conecta (la condición vive en fact_pedidos, no en el detalle)
--   origen     -> no se conecta (el origen vive en fact_pedidos, no en el detalle)
-- Nota: el detalle no descuenta rechazos parciales (~2 % arriba de Ventas). Ver nota del dashboard.

SELECT
  d.primer_dia_mes                    AS mes,
  SUM(vd.cantidad_unidades)           AS unidades_vendidas
FROM dw.fact_ventas_detalle vd
JOIN dw.dim_fecha d      ON d.fecha = vd.fecha
JOIN dw.dim_territorio t ON t.zona_id = vd.zona_id
WHERE 1 = 1
  [[AND {{periodo}}]]
  [[AND {{sucursal}}]]
GROUP BY d.primer_dia_mes
ORDER BY d.primer_dia_mes
;
