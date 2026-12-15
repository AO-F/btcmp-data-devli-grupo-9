/*
KPI: 06 - Venta real por proveedor
Pregunta de negocio: ¿Qué proveedores sostienen el volumen de ventas?
Visualización: Barras horizontales ordenadas por venta real.
Filtros Metabase:
- Período: dw.dim_fecha.fecha
- Sucursal: dw.dim_territorio.sucursal
- Familia: dw.dim_producto.familia
- Marca: dw.dim_producto.marca
- Proveedor: dw.dim_producto.proveedor
*/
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
[[AND {{proveedor}}]]
GROUP BY dw.dim_producto.proveedor
ORDER BY venta_real DESC;
