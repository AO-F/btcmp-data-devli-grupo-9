-- ============================================================================
-- sql/dw/03_dim_cliente.sql
-- Dimensión cliente desnormalizada (4.230 clientes limpios).
-- Regla de alta efectiva acordada: `fecha_alta` guarda `least(c.fecha_alta,
-- primer pedido, primera visita)` para corregir clientes con actividad previa
-- a su fecha administrativa y alinear `03_clientes_nuevos_serie.sql` con las
-- filas generadas en `dw.fact_cartera_mensual`.
-- ============================================================================

drop table if exists dw.dim_cliente cascade;

create table dw.dim_cliente (
    cliente_id               integer      not null,
    codigo                   varchar(20)  not null,
    razon_social             varchar(200) not null,
    condicion_fiscal         varchar(30),
    condicion_venta_habitual varchar(20)  not null,
    lista_precios            varchar(100),
    zona_cliente             varchar(100) not null,
    sucursal_cliente         varchar(100) not null,
    vendedor_asignado_id     integer      not null,
    vendedor_asignado        varchar(150) not null,
    activo                   boolean      not null,
    fecha_alta               date,
    fecha_primera_compra     date,
    anio_mes_primera_compra  char(7),
    constraint pk_dw_dim_cliente primary key (cliente_id),
    constraint uq_dw_dim_cliente_codigo unique (codigo)
);

insert into dw.dim_cliente (
    cliente_id,
    codigo,
    razon_social,
    condicion_fiscal,
    condicion_venta_habitual,
    lista_precios,
    zona_cliente,
    sucursal_cliente,
    vendedor_asignado_id,
    vendedor_asignado,
    activo,
    fecha_alta,
    fecha_primera_compra,
    anio_mes_primera_compra
)
with actividad_pedidos as (
    select
        p.cliente_id,
        min(p.fecha_hora::date) as primera_fecha_pedido,
        min(p.fecha_hora::date) filter (
            where p.estado = 'entregado'
              and p.fecha_hora::date between date '2024-01-01' and date '2025-12-31'
        ) as fecha_primera_compra
    from limpio.pedido p
    group by p.cliente_id
),
actividad_visitas as (
    select
        vis.cliente_id,
        min(vis.fecha_hora::date) as primera_fecha_visita
    from limpio.visita vis
    group by vis.cliente_id
)
select
    c.id as cliente_id,
    c.codigo,
    coalesce(
        nullif(trim(c.razon_social), ''),
        nullif(trim(c.nombre_comercial), ''),
        nullif(trim(coalesce(c.nombre, '') || ' ' || coalesce(c.apellido, '')), ''),
        c.codigo
    ) as razon_social,
    c.condicion_fiscal,
    c.condicion_venta                                                        as condicion_venta_habitual,
    lp.descripcion                                                           as lista_precios,
    z.descripcion                                                            as zona_cliente,
    s.nombre                                                                 as sucursal_cliente,
    c.vendedor_id                                                            as vendedor_asignado_id,
    v.nombre                                                                 as vendedor_asignado,
    c.activo,
    least(c.fecha_alta, ap.primera_fecha_pedido, av.primera_fecha_visita)    as fecha_alta,
    ap.fecha_primera_compra,
    to_char(ap.fecha_primera_compra, 'YYYY-MM')                              as anio_mes_primera_compra
from limpio.cliente c
join limpio.zona z
    on z.id = c.zona_id
join limpio.sucursal s
    on s.id = z.sucursal_id
join limpio.vendedor v
    on v.id = c.vendedor_id
left join limpio.lista_precios lp
    on lp.id = c.lista_precios_id
left join actividad_pedidos ap
    on ap.cliente_id = c.id
left join actividad_visitas av
    on av.cliente_id = c.id
order by c.id;

create index ix_dw_dim_cliente_vendedor_asig on dw.dim_cliente (vendedor_asignado_id);
create index ix_dw_dim_cliente_activo        on dw.dim_cliente (activo);
create index ix_dw_dim_cliente_fecha_alta    on dw.dim_cliente (fecha_alta);

