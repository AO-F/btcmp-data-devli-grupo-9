-- ============================================================================
-- sql/dw/05_dim_vendedor.sql
-- Dimensión vendedor conformada para los 3 roles del negocio:
--   1. vendedor atribuido (fact_pedidos, fact_ventas_detalle)
--   2. vendedor que realizó la visita (fact_visitas)
--   3. vendedor asignado en cartera (fact_cartera_mensual)
-- ============================================================================

drop table if exists dw.dim_vendedor cascade;

create table dw.dim_vendedor (
    vendedor_id                integer      not null,
    codigo                     varchar(20)  not null,
    vendedor                   varchar(150) not null,
    zona_habitual              varchar(100) not null,
    sucursal_habitual          varchar(100) not null,
    porcentaje_comision        numeric(5,2) not null,
    clientes_activos_asignados integer      not null,
    activo                     boolean      not null,
    constraint pk_dw_dim_vendedor primary key (vendedor_id),
    constraint uq_dw_dim_vendedor_codigo unique (codigo)
);

insert into dw.dim_vendedor (
    vendedor_id,
    codigo,
    vendedor,
    zona_habitual,
    sucursal_habitual,
    porcentaje_comision,
    clientes_activos_asignados,
    activo
)
with cartera_actual as (
    select
        c.vendedor_id,
        count(*) filter (where c.activo)::int as clientes_activos_asignados
    from limpio.cliente c
    group by c.vendedor_id
)
select
    v.id                                        as vendedor_id,
    v.codigo,
    v.nombre                                    as vendedor,
    z.descripcion                               as zona_habitual,
    s.nombre                                    as sucursal_habitual,
    coalesce(v.porcentaje_comision, 0)          as porcentaje_comision,
    coalesce(ca.clientes_activos_asignados, 0)  as clientes_activos_asignados,
    v.activo
from limpio.vendedor v
join limpio.zona z
    on z.id = v.zona_id
join limpio.sucursal s
    on s.id = z.sucursal_id
left join cartera_actual ca
    on ca.vendedor_id = v.id
order by v.id;

