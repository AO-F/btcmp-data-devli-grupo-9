/*
KPI: 01 - Venta real del período
Pregunta de negocio: ¿Cuánto vendimos en pesos constantes?
Visualización: Tarjeta KPI.
Filtros Metabase:
- Período: dw.dim_fecha.fecha
- Sucursal: dw.dim_territorio.sucursal
- Familia: dw.dim_producto.familia
- Marca: dw.dim_producto.marca
- Proveedor: dw.dim_producto.proveedor
Nota: La venta por detalle ya descuenta los rechazos parciales (prorrateados por renglón en el dw),
así que cuadra con la pestaña Ventas.
*/
SELECT
    COALESCE(SUM(dw.fact_ventas_detalle.importe_neto_real), 0) AS venta_real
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
[[AND {{proveedor}}]];
