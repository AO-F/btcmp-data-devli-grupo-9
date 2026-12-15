-- ============================================================================
-- sql/dw/12_fact_visitas.sql
-- Grano: 1 visita comercial registrada en 2024-01-01..2025-12-31.
-- `vendedor_id` corresponde al vendedor que realizó la visita (Decisión #6).
-- ============================================================================

drop table if exists dw.fact_visitas cascade;

create table dw.fact_visitas (
    visita_id         bigint       not null,
    fecha             date         not null,
    zona_id           integer      not null,
    vendedor_id       integer      not null,
    cliente_id        integer      not null,
    resultado         varchar(20)  not null,
    motivo_no_compra  varchar(100),
    es_cliente_propio boolean      not null,
    es_madrugada      boolean      not null,
    genero_compra     boolean      not null,
    duracion_seg      integer      not null,
    duracion_min      numeric(8,2) not null
);

insert into dw.fact_visitas (
    visita_id,
    fecha,
    zona_id,
    vendedor_id,
    cliente_id,
    resultado,
    motivo_no_compra,
    es_cliente_propio,
    es_madrugada,
    genero_compra,
    duracion_seg,
    duracion_min
)
select
    v.id                                                    as visita_id,
    v.fecha_hora::date                                      as fecha,
    c.zona_id,
    v.vendedor_id,
    v.cliente_id,
    v.resultado,
    m.descripcion                                           as motivo_no_compra,
    (v.vendedor_id = c.vendedor_id)                         as es_cliente_propio,
    (extract(hour from v.fecha_hora)::int < 8)              as es_madrugada,
    (v.resultado = 'compra')                                as genero_compra,
    coalesce(v.duracion_seg, 0)                             as duracion_seg,
    round((coalesce(v.duracion_seg, 0) / 60.0)::numeric, 2) as duracion_min
from limpio.visita v
join dw.dim_fecha f
    on f.fecha = v.fecha_hora::date
join limpio.cliente c
    on c.id = v.cliente_id
left join limpio.motivo_no_compra m
    on m.id = v.motivo_no_compra_id;

alter table dw.fact_visitas
    add constraint pk_dw_fact_visitas primary key (visita_id);

alter table dw.fact_visitas
    add constraint fk_dw_fvis_fecha
        foreign key (fecha) references dw.dim_fecha (fecha),
    add constraint fk_dw_fvis_zona
        foreign key (zona_id) references dw.dim_territorio (zona_id),
    add constraint fk_dw_fvis_vendedor
        foreign key (vendedor_id) references dw.dim_vendedor (vendedor_id),
    add constraint fk_dw_fvis_cliente
        foreign key (cliente_id) references dw.dim_cliente (cliente_id);

create index ix_dw_fvis_fecha          on dw.fact_visitas (fecha);
create index ix_dw_fvis_zona           on dw.fact_visitas (zona_id);
create index ix_dw_fvis_vendedor       on dw.fact_visitas (vendedor_id);
create index ix_dw_fvis_cliente        on dw.fact_visitas (cliente_id);
create index ix_dw_fvis_fecha_vendedor on dw.fact_visitas (fecha, vendedor_id);

