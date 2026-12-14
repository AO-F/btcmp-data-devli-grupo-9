/*
KPI: 10 - Renglones por pedido (Lines per call)
Pregunta de negocio: ¿Cuántos renglones de productos lleva, en promedio, cada pedido?
Visualización: Serie mensual.
Filtros Metabase:
- Período: dw.dim_fecha.fecha
- Sucursal: dw.dim_territorio.sucursal
- Familia: NO CONECTAR.
- Marca: NO CONECTAR.
- Proveedor: NO CONECTAR.
Cálculo: suma de renglones / cantidad de pedidos entregados.
Se utilizan pedidos completos para no alterar el significado del indicador.
*/
SELECT
    dw.dim_fecha.primer_dia_mes,
    dw.dim_fecha.anio_mes,
    SUM(dw.fact_pedidos.cantidad_renglones) AS total_renglones,
    COUNT(*) AS pedidos_entregados,
    ROUND(
        SUM(dw.fact_pedidos.cantidad_renglones)::numeric
        / NULLIF(COUNT(*), 0),
        2
    ) AS renglones_por_pedido
FROM dw.fact_pedidos
JOIN dw.dim_fecha
    ON dw.dim_fecha.fecha = dw.fact_pedidos.fecha
JOIN dw.dim_territorio
    ON dw.dim_territorio.zona_id = dw.fact_pedidos.zona_id
WHERE dw.fact_pedidos.es_entregado = TRUE
[[AND {{periodo}}]]
[[AND {{sucursal}}]]
GROUP BY
    dw.dim_fecha.primer_dia_mes,
    dw.dim_fecha.anio_mes
ORDER BY dw.dim_fecha.primer_dia_mes;
