-- ============================================================================
-- sql/dw/11_fact_pedidos.sql
-- Grano: 1 pedido despachado (`entregado` o `rechazado`) en 2024-01-01..2025-12-31.
-- Excluye pedidos `cancelado`, `en_carga` y registros fuera de `dw.dim_fecha`.
--
-- Reglas clave:
--   - `vendedor_id` = vendedor atribuido `coalesce(vendedor_atribuido_id, vendedor_id)`.
--   - `origen` normalizado a `preventa | whatsapp | telefono | oficina | sin_dato`.
--   - `cantidad_unidades`, `venta_neta_nominal` y `venta_neta_real` de los
--     pedidos entregados salen directamente de la suma de `dw.fact_ventas_detalle`
--     para garantizar cuadre exacto por construcción entre Ventas y Productos.
-- ============================================================================

drop table if exists dw.fact_pedidos cascade;

create table dw.fact_pedidos (
    pedido_id                       bigint        not null,
    fecha                           date          not null,
    zona_id                         integer       not null,
    cliente_id                      integer       not null,
    vendedor_id                     integer       not null,
    numero_pedido                   varchar(30)   not null,
    origen                          varchar(20)   not null,
    condicion_venta                 varchar(20)   not null,
    estado                          varchar(20)   not null,
    tipo_rechazo                    varchar(10)   not null,
    motivo_rechazo                  varchar(200),
    es_entregado                    boolean       not null,
    es_sin_cargo                    boolean       not null,
    cuenta_para_drop_size           boolean       not null,
    tuvo_visita                     boolean       not null,
    es_primera_compra_cliente       boolean       not null,
    cantidad_renglones              integer       not null,
    cantidad_unidades               numeric(14,3) not null,
    importe_bruto_nominal           numeric(14,2) not null,
    importe_bonificacion_nominal    numeric(14,2) not null,
    importe_despachado_nominal      numeric(14,2) not null,
    importe_despachado_real         numeric(14,2) not null,
    importe_rechazo_parcial_nominal numeric(14,2) not null,
    importe_rechazo_total_nominal   numeric(14,2) not null,
    importe_rechazado_nominal       numeric(14,2) not null,
    importe_rechazado_real          numeric(14,2) not null,
    venta_neta_nominal              numeric(14,2) not null,
    venta_neta_real                 numeric(14,2) not null
);

insert into dw.fact_pedidos (
    pedido_id,
    fecha,
    zona_id,
    cliente_id,
    vendedor_id,
    numero_pedido,
    origen,
    condicion_venta,
    estado,
    tipo_rechazo,
    motivo_rechazo,
    es_entregado,
    es_sin_cargo,
    cuenta_para_drop_size,
    tuvo_visita,
    es_primera_compra_cliente,
    cantidad_renglones,
    cantidad_unidades,
    importe_bruto_nominal,
    importe_bonificacion_nominal,
    importe_despachado_nominal,
    importe_despachado_real,
    importe_rechazo_parcial_nominal,
    importe_rechazo_total_nominal,
    importe_rechazado_nominal,
    importe_rechazado_real,
    venta_neta_nominal,
    venta_neta_real
)
with agg_detalle_entregado as (
    select
        fv.pedido_id,
        sum(fv.cantidad_unidades)    as cantidad_unidades,
        sum(fv.importe_neto_nominal) as venta_neta_nominal,
        sum(fv.importe_neto_real)    as venta_neta_real
    from dw.fact_ventas_detalle fv
    group by fv.pedido_id
),
renglones_por_pedido as (
    select
        pd.pedido_id,
        count(*)::int as cantidad_renglones
    from limpio.pedido_detalle pd
    group by pd.pedido_id
),
rechazos_por_pedido as (
    select
        r.pedido_id,
        max(r.tipo)                                                          as tipo_rechazo,
        max(r.motivo)                                                        as motivo_rechazo,
        coalesce(sum(r.importe_rechazado) filter (where r.tipo = 'parcial'), 0) as importe_parcial,
        coalesce(sum(r.importe_rechazado) filter (where r.tipo = 'total'), 0)   as importe_total,
        coalesce(sum(r.importe_rechazado), 0)                                as importe_rechazado
    from limpio.rechazo r
    group by r.pedido_id
),
primera_compra as (
    select
        p.id as pedido_id
    from (
        select
            p1.id,
            row_number() over (
                partition by p1.cliente_id
                order by p1.fecha_hora, p1.id
            ) as rn
        from limpio.pedido p1
        join dw.dim_fecha f1
            on f1.fecha = p1.fecha_hora::date
        where p1.estado = 'entregado'
    ) p
    where p.rn = 1
)
select
    p.id                                                            as pedido_id,
    p.fecha_hora::date                                              as fecha,
    c.zona_id,
    p.cliente_id,
    coalesce(p.vendedor_atribuido_id, p.vendedor_id)                as vendedor_id,
    coalesce(p.numero, p.id::text)                                  as numero_pedido,
    case
        when p.origen in ('whatsapp', 'telefono', 'oficina') then p.origen
        when p.origen is null or trim(p.origen) = '' then 'sin_dato'
        else 'preventa'
    end                                                             as origen,
    p.condicion_venta,
    p.estado,
    coalesce(
        rp.tipo_rechazo,
        case when p.estado = 'rechazado' then 'total' else 'ninguno' end
    )                                                               as tipo_rechazo,
    rp.motivo_rechazo,
    (p.estado = 'entregado')                                        as es_entregado,
    (p.estado = 'entregado' and p.importe_neto = 0)                 as es_sin_cargo,
    (p.estado = 'entregado' and p.importe_neto > 0)                 as cuenta_para_drop_size,
    (p.visita_id is not null)                                       as tuvo_visita,
    (pc.pedido_id is not null)                                      as es_primera_compra_cliente,
    coalesce(rpp.cantidad_renglones, 0)                             as cantidad_renglones,
    case
        when p.estado = 'entregado' then coalesce(ad.cantidad_unidades, 0)
        else 0
    end                                                             as cantidad_unidades,
    p.importe_bruto                                                 as importe_bruto_nominal,
    p.importe_bonificacion                                          as importe_bonificacion_nominal,
    p.importe_neto                                                  as importe_despachado_nominal,
    round((p.importe_neto * f.factor_a_dic2025)::numeric, 2)        as importe_despachado_real,
    coalesce(rp.importe_parcial, 0)                                 as importe_rechazo_parcial_nominal,
    coalesce(rp.importe_total, 0)                                   as importe_rechazo_total_nominal,
    coalesce(rp.importe_rechazado, 0)                               as importe_rechazado_nominal,
    round((coalesce(rp.importe_rechazado, 0) * f.factor_a_dic2025)::numeric, 2) as importe_rechazado_real,
    case
        when p.estado = 'entregado' then coalesce(ad.venta_neta_nominal, 0)
        else 0
    end                                                             as venta_neta_nominal,
    case
        when p.estado = 'entregado' then coalesce(ad.venta_neta_real, 0)
        else 0
    end                                                             as venta_neta_real
from limpio.pedido p
join dw.dim_fecha f
    on f.fecha = p.fecha_hora::date
join limpio.cliente c
    on c.id = p.cliente_id
left join agg_detalle_entregado ad
    on ad.pedido_id = p.id
left join renglones_por_pedido rpp
    on rpp.pedido_id = p.id
left join rechazos_por_pedido rp
    on rp.pedido_id = p.id
left join primera_compra pc
    on pc.pedido_id = p.id
where p.estado in ('entregado', 'rechazado');

alter table dw.fact_pedidos
    add constraint pk_dw_fact_pedidos primary key (pedido_id);

alter table dw.fact_pedidos
    add constraint fk_dw_fp_fecha
        foreign key (fecha) references dw.dim_fecha (fecha),
    add constraint fk_dw_fp_zona
        foreign key (zona_id) references dw.dim_territorio (zona_id),
    add constraint fk_dw_fp_cliente
        foreign key (cliente_id) references dw.dim_cliente (cliente_id),
    add constraint fk_dw_fp_vendedor
        foreign key (vendedor_id) references dw.dim_vendedor (vendedor_id);

create index ix_dw_fp_fecha                on dw.fact_pedidos (fecha);
create index ix_dw_fp_zona                 on dw.fact_pedidos (zona_id);
create index ix_dw_fp_cliente              on dw.fact_pedidos (cliente_id);
create index ix_dw_fp_vendedor             on dw.fact_pedidos (vendedor_id);
create index ix_dw_fp_fecha_zona_entregado on dw.fact_pedidos (fecha, zona_id, es_entregado);
create index ix_dw_fp_cond_origen          on dw.fact_pedidos (condicion_venta, origen);

