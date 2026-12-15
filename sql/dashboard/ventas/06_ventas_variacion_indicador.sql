-- KPI: 06 · Variación mensual e interanual de la venta real
-- Pregunta de negocio: ¿Crece el negocio contra el mes anterior y contra el mismo mes del año pasado?
-- Visualización: dos tarjetas "Número" con la misma pregunta, una con la columna variacion_mensual y otra
--   con variacion_interanual, en formato porcentaje (la consulta devuelve 0 a 1).
-- Devuelve UNA sola fila: el último mes con datos (dic-2025) comparado contra el mes anterior (nov-2025)
--   y contra el mismo mes del año anterior (dic-2024). Una sola fila, porque la tarjeta "Número" muestra
--   la primera fila que recibe.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> NO se conecta (decisión del documento de KPIs: siempre compara 2025 con 2024; con el
--                 período filtrado, LAG no vería los meses de comparación)
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen

WITH mensual AS (
  SELECT
    dim_fecha.primer_dia_mes        AS mes,
    SUM(fact_pedidos.venta_neta_real) AS venta_real
  FROM dw.fact_pedidos
  JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
  JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
  WHERE fact_pedidos.es_entregado
    [[AND {{sucursal}}]]
    [[AND {{condicion}}]]
    [[AND {{origen}}]]
  GROUP BY dim_fecha.primer_dia_mes
),
con_comparables AS (
  SELECT
    mes,
    venta_real,
    LAG(venta_real)  OVER (ORDER BY mes) AS venta_mes_anterior,
    LAG(venta_real, 12) OVER (ORDER BY mes) AS venta_mismo_mes_anio_anterior
  FROM mensual
)
SELECT
  mes,
  venta_real,
  (venta_real - venta_mes_anterior) / NULLIF(venta_mes_anterior, 0)                       AS variacion_mensual,
  (venta_real - venta_mismo_mes_anio_anterior) / NULLIF(venta_mismo_mes_anio_anterior, 0) AS variacion_interanual
FROM con_comparables
ORDER BY mes DESC
LIMIT 1
;
