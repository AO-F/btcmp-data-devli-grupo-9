-- KPI: 06 · Variación mensual e interanual de la venta real
-- Pregunta de negocio: ¿Crece el negocio contra el mes anterior y contra el mismo mes del año pasado?
-- Visualización: Indicador con flecha (una tarjeta para mensual, otra para interanual).
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha   (la consulta calcula el mes elegido y sus comparables)
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Regla: la interanual solo existe para 2025 (no hay 2023). Para 2024 devuelve NULL.

WITH mensual AS (
  SELECT
    d.primer_dia_mes AS mes,
    SUM(fp.venta_neta_real) AS venta_real
  FROM dw.fact_pedidos fp
  JOIN dw.dim_fecha d      ON d.fecha = fp.fecha
  JOIN dw.dim_territorio t ON t.zona_id = fp.zona_id
  WHERE 1 = 1
    [[AND {{periodo}}]]
    [[AND {{sucursal}}]]
    [[AND {{condicion}}]]
    [[AND {{origen}}]]
  GROUP BY d.primer_dia_mes
),
con_comparables AS (
  SELECT
    mes,
    venta_real,
    LAG(venta_real, 1)  OVER (ORDER BY mes) AS venta_mes_anterior,
    LAG(venta_real, 12) OVER (ORDER BY mes) AS venta_mismo_mes_anio_anterior
  FROM mensual
)
SELECT
  mes,
  venta_real,
  (venta_real - venta_mes_anterior) / NULLIF(venta_mes_anterior, 0)                     AS variacion_mensual,
  (venta_real - venta_mismo_mes_anio_anterior) / NULLIF(venta_mismo_mes_anio_anterior, 0) AS variacion_interanual
FROM con_comparables
ORDER BY mes
;
