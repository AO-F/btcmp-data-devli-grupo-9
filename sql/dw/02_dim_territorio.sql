-- ============================================================================
-- sql/dw/02_dim_territorio.sql
-- Dimensión geográfica conformada (30 zonas -> 2 sucursales).
-- Punto único de filtro global `Sucursal` y filtro `Zona` en las 4 pestañas.
-- ============================================================================

drop table if exists dw.dim_territorio cascade;

create table dw.dim_territorio (
    zona_id     integer      not null,
    zona_codigo varchar(20)  not null,
    zona        varchar(100) not null,
    localidad   varchar(100) not null,
    sucursal_id integer      not null,
    sucursal    varchar(100) not null,
    constraint pk_dw_dim_territorio primary key (zona_id),
    constraint uq_dw_dim_territorio_codigo unique (zona_codigo)
);

insert into dw.dim_territorio (
    zona_id,
    zona_codigo,
    zona,
    localidad,
    sucursal_id,
    sucursal
)
select
    z.id                                            as zona_id,
    z.codigo                                        as zona_codigo,
    z.descripcion                                   as zona,
    coalesce(z.localidad, s.localidad, 'SIN DATO')  as localidad,
    s.id                                            as sucursal_id,
    s.nombre                                        as sucursal
from limpio.zona z
join limpio.sucursal s
    on s.id = z.sucursal_id
order by z.id;

create index ix_dw_dim_territorio_sucursal on dw.dim_territorio (sucursal);
create index ix_dw_dim_territorio_zona     on dw.dim_territorio (zona);

