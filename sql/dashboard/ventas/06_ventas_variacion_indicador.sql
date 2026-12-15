-- KPI: 06 · Variación mensual e interanual de la venta real
-- Pregunta de negocio: ¿Crece el negocio contra el mes anterior y contra el mismo mes del año pasado?
-- Visualización: Indicador con flecha (una tarjeta para mensual, otra para interanual).
-- Ojo con el filtro Período: LAG compara contra las filas que quedan después de filtrar.
--   La variación interanual necesita los 12 meses anteriores dentro del período elegido (si se filtra
--   solo 2025, sale vacía); la mensual necesita el mes anterior. Para la tarjeta interanual, no conectar
--   el filtro Período y mirar el último mes con datos.
-- Filtros de Metabase (Field Filter -> columna):
--   periodo    -> dw.fact_pedidos.fecha   (la consulta calcula el mes elegido y sus comparables)
--   sucursal   -> dw.dim_territorio.sucursal
--   condicion  -> dw.fact_pedidos.condicion_venta
--   origen     -> dw.fact_pedidos.origen
-- Regla: la interanual solo existe para 2025 (no hay 2023). Para 2024 devuelve NULL.

WITH mensual AS (
  SELECT
    dim_fecha.primer_dia_mes AS mes,
    SUM(fact_pedidos.venta_neta_real) AS venta_real
  FROM dw.fact_pedidos
  JOIN dw.dim_fecha      ON dim_fecha.fecha = fact_pedidos.fecha
  JOIN dw.dim_territorio ON dim_territorio.zona_id = fact_pedidos.zona_id
  WHERE 1 = 1
    [[AND {{periodo}}]]
    [[AND {{sucursal}}]]
    [[AND {{condicion}}]]
    [[AND {{origen}}]]
  GROUP BY dim_fecha.primer_dia_mes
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
