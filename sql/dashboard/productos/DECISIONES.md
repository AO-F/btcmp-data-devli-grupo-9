# Pestaña Productos: decisiones

Decisiones tomadas al armar las consultas de esta carpeta, sobre el modelo de la Propuesta 2.

| **#** | **Tema** | **Decisión** | **Archivo** |
|---|---|---|---|
| 1 | Venta real | Se calcula desde `fact_ventas_detalle`, sumando `importe_neto_real`. Este importe representa el subtotal de los renglones deflactado a pesos de diciembre de 2025. | `01`, `04`, `05`, `06`, `07`, `09` |
| 2 | Rechazos parciales | La venta calculada desde el detalle no descuenta los rechazos parciales, ya que estos se registran a nivel de pedido y no de producto. Por eso, puede diferir de la venta neta de la pestaña Ventas. | `01`, `02`, `04`, `05`, `06`, `07`, `09` |
| 3 | Variación del período | Se compara la venta real del período seleccionado contra el período inmediatamente anterior, con igual cantidad de días. Si la venta anterior es cero, la variación porcentual devuelve `NULL`. | `02` |
| 4 | Productos distintos | Se cuentan los productos diferentes que registraron al menos un renglón vendido durante el período y bajo los filtros seleccionados. | `03` |
| 5 | Participación por proveedor | El porcentaje se calcula sobre la venta total de los proveedores que cumplen los filtros. El filtro Proveedor no debe conectarse a esta pregunta, porque alteraría el denominador y podría devolver 100 %. | `07` |
| 6 | Estacionalidad | Se calcula el promedio de venta de cada mes calendario y se lo compara con el promedio mensual general de la familia. No se conecta el filtro Período, porque se necesita el historial completo disponible. | `08` |
| 7 | Top 20 productos | Se presentan dos rankings independientes: uno ordenado por venta real y otro por unidades vendidas. Ambos respetan los filtros de la pestaña. | `09` |
| 8 | Renglones por pedido | Se calcula la cantidad promedio de renglones por pedido entregado. Se utilizan pedidos completos y no se conectan los filtros Familia, Marca ni Proveedor, porque el indicador se calcula a nivel de pedido. | `10` |

## Convenciones

- **Pesos constantes:** las métricas de venta utilizan importes deflactados a pesos de diciembre de 2025 mediante `importe_neto_real`.
- **Porcentajes:** la variación del período y la participación por proveedor devuelven valores de 0 a 100. En Metabase deben configurarse con formato numérico, no como proporciones de 0 a 1.
- **Índice estacional:** un valor de `1` representa el promedio mensual general de la familia; valores superiores indican meses por encima de ese promedio.
- **Tablas sin alias:** se utilizan nombres completos de tablas para facilitar la asociación de los Field Filters de Metabase.
- **Filtros opcionales:** se utiliza la sintaxis `[[AND {{filtro}}]]`. Para probar las consultas directamente en `psql`, deben eliminarse o reemplazarse los bloques opcionales.
- **Filtros Field Filter:** cada variable debe asociarse al campo correspondiente del modelo `dw` en Metabase.
- **Filtros específicos:** la conexión de cada filtro depende del significado del indicador. No todos los filtros globales deben afectar todas las preguntas.
- **Grano de análisis:** las ventas por producto se calculan desde `fact_ventas_detalle`; los indicadores de pedidos se calculan desde `fact_pedidos`.
