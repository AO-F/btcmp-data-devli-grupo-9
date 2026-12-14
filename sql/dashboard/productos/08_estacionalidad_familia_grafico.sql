/*
KPI: 08 - Estacionalidad por familia
Pregunta de negocio: ¿En qué meses del año se vende más o menos cada familia?
Visualización: Mapa de calor familia x mes.
Filtros Metabase:
- Período: NO CONECTAR. Se necesitan todos los meses disponibles.
- Sucursal: dw.dim_territorio.sucursal
- Familia: dw.dim_producto.familia
- Marca: dw.dim_producto.marca
- Proveedor: dw.dim_producto.proveedor
Cálculo: promedio de venta de cada mes calendario / promedio mensual general de la familia.
El índice 1 representa el promedio; valores superiores indican meses de mayor venta.
*/
WITH meses AS (
    SELECT DISTINCT
        dw.dim_fecha.primer_dia_mes,
        dw.dim_fecha.mes,
        dw.dim_fecha.nombre_mes
    FROM dw.dim_fecha
    WHERE dw.dim_fecha.es_primer_dia_mes = TRUE
),
familias AS (
    SELECT DISTINCT
        dw.dim_producto.familia
    FROM dw.dim_producto
    WHERE 1 = 1
    [[AND {{familia}}]]
    [[AND {{marca}}]]
    [[AND {{proveedor}}]]
),
ventas_mensuales AS (
    SELECT
        dw.dim_producto.familia,
        dw.dim_fecha.primer_dia_mes,
        SUM(dw.fact_ventas_detalle.importe_neto_real) AS venta_real
    FROM dw.fact_ventas_detalle
    JOIN dw.dim_fecha
        ON dw.dim_fecha.fecha = dw.fact_ventas_detalle.fecha
    JOIN dw.dim_territorio
        ON dw.dim_territorio.zona_id = dw.fact_ventas_detalle.zona_id
    JOIN dw.dim_producto
        ON dw.dim_producto.producto_id = dw.fact_ventas_detalle.producto_id
    WHERE 1 = 1
    [[AND {{sucursal}}]]
    [[AND {{familia}}]]
    [[AND {{marca}}]]
    [[AND {{proveedor}}]]
    GROUP BY
        dw.dim_producto.familia,
        dw.dim_fecha.primer_dia_mes
),
grilla AS (
    SELECT
        familias.familia,
        meses.mes,
        meses.nombre_mes,
        meses.primer_dia_mes,
        COALESCE(ventas_mensuales.venta_real, 0) AS venta_real
    FROM familias
    CROSS JOIN meses
    LEFT JOIN ventas_mensuales
        ON ventas_mensuales.familia = familias.familia
       AND ventas_mensuales.primer_dia_mes = meses.primer_dia_mes
),
promedios AS (
    SELECT
        familia,
        mes,
        nombre_mes,
        AVG(venta_real) AS promedio_venta_mes
    FROM grilla
    GROUP BY familia, mes, nombre_mes
),
indices AS (
    SELECT
        familia,
        mes,
        nombre_mes,
        promedio_venta_mes,
        AVG(promedio_venta_mes) OVER (
            PARTITION BY familia
        ) AS promedio_mensual_general
    FROM promedios
)
SELECT
    familia,
    mes,
    nombre_mes,
    promedio_venta_mes,
    ROUND(
        promedio_venta_mes / NULLIF(promedio_mensual_general, 0),
        4
    ) AS indice_estacional
FROM indices
ORDER BY familia, mes;
