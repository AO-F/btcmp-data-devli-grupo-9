-- ============================================================================
-- sql/dw/10_fact_ventas_detalle.sql
-- Grano: 1 renglón de `limpio.pedido_detalle` de pedido `entregado` dentro del
-- período 2024-01-01..2025-12-31.
--
-- Regla acordada sobre rechazos parciales:
--   Como `limpio.rechazo` no registra detalle por producto, el rechazo parcial
--   del pedido se prorratea uniformemente en cada renglón con:
--     factor_entrega = 1 - importe_rechazado_parcial / importe_despachado
--   aplicado tanto a `cantidad_unidades` como a `importe_neto_nominal` e
--   `importe_neto_real`. Así `fact_pedidos` suma los renglones y ambas tablas
--   cuadran al centavo y a la milésima de unidad por construcción.
-- ============================================================================

drop table if exists dw.fact_ventas_detalle cascade;

create table dw.fact_ventas_detalle (
    linea_id                     bigint        not null,
    pedido_id                    bigint        not null,
    fecha                        date          not null,
    zona_id                      integer       not null,
    cliente_id                   integer       not null,
    vendedor_id                  integer       not null,
    producto_id                  integer       not null,
    unidad_medida_origen         varchar(10)   not null,
    cantidad_unidades            numeric(14,3) not null,
    importe_bruto_nominal        numeric(14,2) not null,
    importe_bonificacion_nominal numeric(14,2) not null,
    importe_neto_nominal         numeric(14,2) not null,
    importe_neto_real            numeric(14,2) not null
);

insert into dw.fact_ventas_detalle (
    linea_id,
    pedido_id,
    fecha,
    zona_id,
    cliente_id,
    vendedor_id,
    producto_id,
    unidad_medida_origen,
    cantidad_unidades,
    importe_bruto_nominal,
    importe_bonificacion_nominal,
    importe_neto_nominal,
    importe_neto_real
)
with rechazos_parciales as (
    select
        r.pedido_id,
        sum(r.importe_rechazado) as importe_rechazo_parcial
    from limpio.rechazo r
    where r.tipo = 'parcial'
    group by r.pedido_id
),
pedidos_entregados as (
    select
        p.id                                                as pedido_id,
        p.fecha_hora::date                                  as fecha,
        c.zona_id,
        p.cliente_id,
        coalesce(p.vendedor_atribuido_id, p.vendedor_id)    as vendedor_id,
        f.factor_a_dic2025,
        case
            when p.importe_neto > 0 then greatest(
                0::numeric,
                1::numeric - coalesce(rp.importe_rechazo_parcial, 0) / p.importe_neto
            )
            else 1::numeric
        end                                                 as factor_entrega
    from limpio.pedido p
    join dw.dim_fecha f
        on f.fecha = p.fecha_hora::date
    join limpio.cliente c
        on c.id = p.cliente_id
    left join rechazos_parciales rp
        on rp.pedido_id = p.id
    where p.estado = 'entregado'
)
select
    pd.id                                                                       as linea_id,
    pe.pedido_id,
    pe.fecha,
    pe.zona_id,
    pe.cliente_id,
    pe.vendedor_id,
    pd.producto_id,
    pd.unidad_medida                                                            as unidad_medida_origen,
    round((pd.cantidad_unidades * pe.factor_entrega)::numeric, 3)               as cantidad_unidades,
    round((pd.cantidad * pd.precio_unitario)::numeric, 2)                       as importe_bruto_nominal,
    round((pd.cantidad * pd.precio_unitario - pd.subtotal)::numeric, 2)         as importe_bonificacion_nominal,
    round((pd.subtotal * pe.factor_entrega)::numeric, 2)                        as importe_neto_nominal,
    round((pd.subtotal * pe.factor_entrega * pe.factor_a_dic2025)::numeric, 2)  as importe_neto_real
from limpio.pedido_detalle pd
join pedidos_entregados pe
    on pe.pedido_id = pd.pedido_id;

alter table dw.fact_ventas_detalle
    add constraint pk_dw_fact_ventas_detalle primary key (linea_id);

alter table dw.fact_ventas_detalle
    add constraint fk_dw_fvd_fecha
        foreign key (fecha) references dw.dim_fecha (fecha),
    add constraint fk_dw_fvd_zona
        foreign key (zona_id) references dw.dim_territorio (zona_id),
    add constraint fk_dw_fvd_cliente
        foreign key (cliente_id) references dw.dim_cliente (cliente_id),
    add constraint fk_dw_fvd_vendedor
        foreign key (vendedor_id) references dw.dim_vendedor (vendedor_id),
    add constraint fk_dw_fvd_producto
        foreign key (producto_id) references dw.dim_producto (producto_id);

create index ix_dw_fvd_fecha          on dw.fact_ventas_detalle (fecha);
create index ix_dw_fvd_zona           on dw.fact_ventas_detalle (zona_id);
create index ix_dw_fvd_producto       on dw.fact_ventas_detalle (producto_id);
create index ix_dw_fvd_cliente        on dw.fact_ventas_detalle (cliente_id);
create index ix_dw_fvd_vendedor       on dw.fact_ventas_detalle (vendedor_id);
create index ix_dw_fvd_fecha_producto on dw.fact_ventas_detalle (fecha, producto_id);
create index ix_dw_fvd_fecha_zona     on dw.fact_ventas_detalle (fecha, zona_id);

