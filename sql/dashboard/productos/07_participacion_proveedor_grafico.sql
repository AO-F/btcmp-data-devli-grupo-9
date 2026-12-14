/*
KPI: 07 - Participación por proveedor
Pregunta de negocio: ¿Qué porcentaje de la venta total representa cada proveedor?
Visualización: Barras al 100 % o tabla con porcentajes.
Filtros Metabase:
- Período: dw.dim_fecha.fecha
- Sucursal: dw.dim_territorio.sucursal
- Familia: dw.dim_producto.familia
- Marca: dw.dim_producto.marca
- Proveedor: NO CONECTAR. Alteraría el denominador y daría 100 %.
*/
WITH ventas_proveedor AS (
    SELECT
        dw.dim_producto.proveedor,
        SUM(dw.fact_ventas_detalle.importe_neto_real) AS venta_real
    FROM dw.fact_ventas_detalle
    JOIN dw.dim_fecha
        ON dw.dim_fecha.fecha = dw.fact_ventas_detalle.fecha
    JOIN dw.dim_territorio
        ON dw.dim_territorio.zona_id = dw.fact_ventas_detalle.zona_id
    JOIN dw.dim_producto
        ON dw.dim_producto.producto_id = dw.fact_ventas_detalle.producto_id
    WHERE 1 = 1
    [[AND {{periodo}}]]
    [[AND {{sucursal}}]]
    [[AND {{familia}}]]
    [[AND {{marca}}]]
    GROUP BY dw.dim_producto.proveedor
)
SELECT
    proveedor,
    venta_real,
    ROUND(
        100.0 * venta_real / NULLIF(SUM(venta_real) OVER (), 0),
        2
    ) AS participacion_porcentual
FROM ventas_proveedor
ORDER BY venta_real DESC;
