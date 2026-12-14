/*
KPI: 02 - Variación contra período anterior
Pregunta de negocio: ¿La venta filtrada creció o cayó respecto del período anterior de igual duración?
Visualización: Tarjeta KPI con variación porcentual.
Filtros Metabase:
- Período: dw.dim_fecha.fecha
- Sucursal: dw.dim_territorio.sucursal
- Familia: dw.dim_producto.familia
- Marca: dw.dim_producto.marca
- Proveedor: dw.dim_producto.proveedor
Nota: Requiere seleccionar un período. La comparación utiliza el período inmediatamente anterior,
de igual cantidad de días. Si la venta anterior es cero, devuelve NULL.
*/
WITH rango AS (
    SELECT
        MIN(dw.dim_fecha.fecha) AS fecha_inicio,
        MAX(dw.dim_fecha.fecha) AS fecha_fin
    FROM dw.dim_fecha
    WHERE 1 = 1
    [[AND {{periodo}}]]
),
ventas AS (
    SELECT
        COALESCE(SUM(
            CASE
                WHEN dw.fact_ventas_detalle.fecha
                     BETWEEN rango.fecha_inicio AND rango.fecha_fin
                THEN dw.fact_ventas_detalle.importe_neto_real
                ELSE 0
            END
        ), 0) AS venta_actual,
        COALESCE(SUM(
            CASE
                WHEN dw.fact_ventas_detalle.fecha
                     BETWEEN rango.fecha_inicio - (rango.fecha_fin - rango.fecha_inicio + 1)
                         AND rango.fecha_inicio - 1
                THEN dw.fact_ventas_detalle.importe_neto_real
                ELSE 0
            END
        ), 0) AS venta_anterior
    FROM dw.fact_ventas_detalle
    CROSS JOIN rango
    JOIN dw.dim_territorio
        ON dw.dim_territorio.zona_id = dw.fact_ventas_detalle.zona_id
    JOIN dw.dim_producto
        ON dw.dim_producto.producto_id = dw.fact_ventas_detalle.producto_id
    WHERE dw.fact_ventas_detalle.fecha
          BETWEEN rango.fecha_inicio - (rango.fecha_fin - rango.fecha_inicio + 1)
              AND rango.fecha_fin
    [[AND {{sucursal}}]]
    [[AND {{familia}}]]
    [[AND {{marca}}]]
    [[AND {{proveedor}}]]
)
SELECT
    venta_actual,
    venta_anterior,
    ROUND(
        100.0 * (venta_actual - venta_anterior)
        / NULLIF(venta_anterior, 0),
        2
    ) AS variacion_porcentual
FROM ventas;
