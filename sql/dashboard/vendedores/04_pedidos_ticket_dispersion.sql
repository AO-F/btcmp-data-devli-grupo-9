-- KPI: 4. Pedidos y ticket por vendedor — principal
-- Pregunta de negocio: ¿un vendedor vende mucho porque hace muchos pedidos o porque cada pedido es grande?
-- Visualización: dispersión, un punto por vendedor.
--   Eje X: pedidos entregados. Eje Y: drop size real. Tamaño del punto: venta neta real.
-- Fórmulas: drop size real = venta neta real / pedidos entregados sin los pedidos sin cargo (decisión 4);
--   vendedor atribuido (decisión 6).
-- Filtros de Metabase (variables tipo Field Filter):
--   {{periodo}}  -> dw.fact_pedidos.fecha
--   {{sucursal}} -> dw.dim_territorio.sucursal
--   {{zona}}     -> dw.dim_territorio.zona
--   Vendedor: no se conecta (con un solo punto la comparación pierde sentido).
-- Excluye a los vendedores sin ninguna visita en la base (VENTA MOSTRADOR y RESIDENTES): no hacen
--   preventa. Tienen clientes asignados que nunca se visitan y aparecían con cobertura 0 %, y RESIDENTES
--   tiene un solo pedido de $ 11,5 millones que aplastaba la escala del gráfico de dispersión.
select
    dim_vendedor.vendedor,
    count(*) as pedidos_entregados,
    round(sum(fact_pedidos.venta_neta_real) filter (where fact_pedidos.cuenta_para_drop_size)
          / nullif(count(*) filter (where fact_pedidos.cuenta_para_drop_size), 0), 2) as drop_size_real,
    sum(fact_pedidos.venta_neta_real) as venta_neta_real
from dw.fact_pedidos
join dw.dim_vendedor   on dim_vendedor.vendedor_id = fact_pedidos.vendedor_id
join dw.dim_territorio on dim_territorio.zona_id = fact_pedidos.zona_id
where fact_pedidos.es_entregado
  and exists (select 1 from dw.fact_visitas where fact_visitas.vendedor_id = dim_vendedor.vendedor_id)
  [[and {{periodo}}]]
  [[and {{sucursal}}]]
  [[and {{zona}}]]
group by dim_vendedor.vendedor;
