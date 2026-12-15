-- ============================================================================
-- sql/dw/13_fact_cartera_mensual.sql
-- Snapshot periódico mensual de cartera (grano: mes_fecha x cliente_id).
--
-- Reglas cerradas con las pestañas Clientes y Vendedores:
--   1. Filas solo desde el mes de alta efectiva del cliente:
--      `mes_fecha >= date_trunc('month', dim_cliente.fecha_alta)::date`.
--   2. `es_activo_cartera`: activo hoy (`dim_cliente.activo`) O compró o fue
--      visitado en ese mes o en los 3 meses anteriores (ventana móvil 3m,
--      consistente con `es_cliente_perdido_3m`).
--   3. `fue_visitado_por_asignado`: recibió visita de su `vendedor_asignado_id`
--      actual (`limpio.cliente.vendedor_id`), no de cualquier vendedor.
--   4. PK compuesta `(mes_fecha, cliente_id)` y 4 FKs explícitas hacia dimensiones.
-- ============================================================================

drop table if exists dw.fact_cartera_mensual cascade;

create table dw.fact_cartera_mensual (
    mes_fecha                   date          not null,
    cliente_id                  integer       not null,
    zona_id                     integer       not null,
    vendedor_asignado_id        integer       not null,
    es_activo_cartera           boolean       not null,
    compro_en_mes               boolean       not null,
    es_cliente_nuevo            boolean       not null,
    compro_ultimos_3m           boolean       not null,
    es_cliente_perdido_3m       boolean       not null,
    meses_sin_compra            smallint,
    cantidad_pedidos_entregados integer       not null,
    venta_neta_nominal          numeric(14,2) not null,
    venta_neta_real             numeric(14,2) not null,
    fue_visitado_en_mes         boolean       not null,
    fue_visitado_por_asignado   boolean       not null,
    cantidad_visitas_mes        integer       not null,
    cantidad_visitas_compra_mes integer       not null
);

insert into dw.fact_cartera_mensual (
    mes_fecha,
    cliente_id,
    zona_id,
    vendedor_asignado_id,
    es_activo_cartera,
    compro_en_mes,
    es_cliente_nuevo,
    compro_ultimos_3m,
    es_cliente_perdido_3m,
    meses_sin_compra,
    cantidad_pedidos_entregados,
    venta_neta_nominal,
    venta_neta_real,
    fue_visitado_en_mes,
    fue_visitado_por_asignado,
    cantidad_visitas_mes,
    cantidad_visitas_compra_mes
)
with meses as (
    select f.fecha as mes_fecha
    from dw.dim_fecha f
    where f.es_primer_dia_mes
),
compras_mes as (
    select
        date_trunc('month', fp.fecha)::date as mes_fecha,
        fp.cliente_id,
        count(*)::int                       as cantidad_pedidos_entregados,
        sum(fp.venta_neta_nominal)          as venta_neta_nominal,
        sum(fp.venta_neta_real)             as venta_neta_real
    from dw.fact_pedidos fp
    where fp.es_entregado
    group by 1, 2
),
visitas_mes as (
    select
        date_trunc('month', fv.fecha)::date                 as mes_fecha,
        fv.cliente_id,
        count(*)::int                                       as cantidad_visitas_mes,
        count(*) filter (where fv.genero_compra)::int       as cantidad_visitas_compra_mes,
        coalesce(bool_or(fv.es_cliente_propio), false)      as fue_visitado_por_asignado
    from dw.fact_visitas fv
    group by 1, 2
),
grilla_24m as (
    -- Grilla densa 24 meses x cliente para calcular ventanas móviles exactas
    -- por mes calendario antes de recortar desde el mes de alta efectiva.
    select
        m.mes_fecha,
        dc.cliente_id,
        lc.zona_id,
        dc.vendedor_asignado_id,
        dc.activo                                           as activo_hoy,
        dc.fecha_alta,
        (coalesce(cm.cantidad_pedidos_entregados, 0) > 0)   as compro_en_mes,
        coalesce(cm.cantidad_pedidos_entregados, 0)         as cantidad_pedidos_entregados,
        coalesce(cm.venta_neta_nominal, 0::numeric(14,2))   as venta_neta_nominal,
        coalesce(cm.venta_neta_real, 0::numeric(14,2))      as venta_neta_real,
        (coalesce(vm.cantidad_visitas_mes, 0) > 0)          as fue_visitado_en_mes,
        coalesce(vm.fue_visitado_por_asignado, false)       as fue_visitado_por_asignado,
        coalesce(vm.cantidad_visitas_mes, 0)                as cantidad_visitas_mes,
        coalesce(vm.cantidad_visitas_compra_mes, 0)         as cantidad_visitas_compra_mes
    from meses m
    cross join dw.dim_cliente dc
    join limpio.cliente lc
        on lc.id = dc.cliente_id
    left join compras_mes cm
        on cm.mes_fecha = m.mes_fecha
       and cm.cliente_id = dc.cliente_id
    left join visitas_mes vm
        on vm.mes_fecha = m.mes_fecha
       and vm.cliente_id = dc.cliente_id
),
con_ventanas as (
    select
        g.mes_fecha,
        g.cliente_id,
        g.zona_id,
        g.vendedor_asignado_id,
        g.fecha_alta,
        (
            g.activo_hoy
            or coalesce(
                bool_or(g.compro_en_mes or g.fue_visitado_en_mes) over (
                    partition by g.cliente_id
                    order by g.mes_fecha
                    rows between 3 preceding and current row
                ),
                false
            )
        ) as es_activo_cartera,
        g.compro_en_mes,
        (
            g.fecha_alta is not null
            and date_trunc('month', g.fecha_alta)::date = g.mes_fecha
        ) as es_cliente_nuevo,
        coalesce(
            bool_or(g.compro_en_mes) over (
                partition by g.cliente_id
                order by g.mes_fecha
                rows between 3 preceding and 1 preceding
            ),
            false
        ) as compro_ultimos_3m,
        max(case when g.compro_en_mes then g.mes_fecha end) over (
            partition by g.cliente_id
            order by g.mes_fecha
            rows between unbounded preceding and 1 preceding
        ) as ultima_compra_previa,
        g.cantidad_pedidos_entregados,
        g.venta_neta_nominal,
        g.venta_neta_real,
        g.fue_visitado_en_mes,
        g.fue_visitado_por_asignado,
        g.cantidad_visitas_mes,
        g.cantidad_visitas_compra_mes
    from grilla_24m g
)
select
    cv.mes_fecha,
    cv.cliente_id,
    cv.zona_id,
    cv.vendedor_asignado_id,
    cv.es_activo_cartera,
    cv.compro_en_mes,
    cv.es_cliente_nuevo,
    cv.compro_ultimos_3m,
    (cv.compro_ultimos_3m and not cv.compro_en_mes) as es_cliente_perdido_3m,
    case
        when cv.ultima_compra_previa is not null then (
            (extract(year from cv.mes_fecha)::int - extract(year from cv.ultima_compra_previa)::int) * 12
            + (extract(month from cv.mes_fecha)::int - extract(month from cv.ultima_compra_previa)::int)
        )::smallint
        else null
    end as meses_sin_compra,
    cv.cantidad_pedidos_entregados,
    cv.venta_neta_nominal,
    cv.venta_neta_real,
    cv.fue_visitado_en_mes,
    cv.fue_visitado_por_asignado,
    cv.cantidad_visitas_mes,
    cv.cantidad_visitas_compra_mes
from con_ventanas cv
where cv.fecha_alta is null
   or cv.mes_fecha >= date_trunc('month', cv.fecha_alta)::date
order by cv.mes_fecha, cv.cliente_id;

alter table dw.fact_cartera_mensual
    add constraint pk_dw_fact_cartera_mensual primary key (mes_fecha, cliente_id);

alter table dw.fact_cartera_mensual
    add constraint fk_dw_fcm_mes
        foreign key (mes_fecha) references dw.dim_fecha (fecha),
    add constraint fk_dw_fcm_cliente
        foreign key (cliente_id) references dw.dim_cliente (cliente_id),
    add constraint fk_dw_fcm_zona
        foreign key (zona_id) references dw.dim_territorio (zona_id),
    add constraint fk_dw_fcm_vendedor_asig
        foreign key (vendedor_asignado_id) references dw.dim_vendedor (vendedor_id);

create index ix_dw_fcm_mes          on dw.fact_cartera_mensual (mes_fecha);
create index ix_dw_fcm_zona         on dw.fact_cartera_mensual (zona_id);
create index ix_dw_fcm_vendedor     on dw.fact_cartera_mensual (vendedor_asignado_id);
create index ix_dw_fcm_mes_zona     on dw.fact_cartera_mensual (mes_fecha, zona_id);
create index ix_dw_fcm_mes_vendedor on dw.fact_cartera_mensual (mes_fecha, vendedor_asignado_id);

