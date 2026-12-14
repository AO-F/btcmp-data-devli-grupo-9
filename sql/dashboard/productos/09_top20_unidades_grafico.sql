/*
KPI: 09 - Top 20 productos por unidades
Pregunta de negocio: ¿Cuáles son los 20 productos con mayor volumen físico vendido?
Visualización: Tabla ordenada por unidades descendentes.
Filtros Metabase:
- Período: dw.dim_fecha.fecha
- Sucursal: dw.dim_territorio.sucursal
- Familia: dw.dim_producto.familia
- Marca: dw.dim_producto.marca
- Proveedor: dw.dim_producto.proveedor
*/
SELECT
    dw.dim_producto.producto_id,
    dw.dim_producto.codigo,
    dw.dim_producto.producto,
    dw.dim_producto.familia,
    dw.dim_producto.marca,
    dw.dim_producto.proveedor,
    SUM(dw.fact_ventas_detalle.cantidad_unidades) AS unidades_vendidas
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
GROUP BY
    dw.dim_producto.producto_id,
    dw.dim_producto.codigo,
    dw.dim_producto.producto,
    dw.dim_producto.familia,
    dw.dim_producto.marca,
    dw.dim_producto.proveedor
ORDER BY unidades_vendidas DESC
LIMIT 20;
