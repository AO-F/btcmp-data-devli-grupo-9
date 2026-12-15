-- ============================================================================
-- sql/dw/04_dim_producto.sql
-- Dimensión producto desnormalizada (producto + familia + marca + proveedor).
-- Incluye el registro comodín `DESCONOCIDO` (id = 997) marcado con
-- `es_comodin = true` y atributos faltantes completados en `'DESCONOCIDO'`.
-- ============================================================================

drop table if exists dw.dim_producto cascade;

create table dw.dim_producto (
    producto_id        integer       not null,
    codigo             varchar(30)   not null,
    producto           varchar(250)  not null,
    familia            varchar(100)  not null,
    marca              varchar(100)  not null,
    proveedor          varchar(200)  not null,
    unidades_por_bulto integer       not null,
    peso_kg            numeric(10,3),
    es_comodin         boolean       not null,
    activo             boolean       not null,
    constraint pk_dw_dim_producto primary key (producto_id),
    constraint uq_dw_dim_producto_codigo unique (codigo)
);

insert into dw.dim_producto (
    producto_id,
    codigo,
    producto,
    familia,
    marca,
    proveedor,
    unidades_por_bulto,
    peso_kg,
    es_comodin,
    activo
)
select
    p.id                                        as producto_id,
    p.codigo,
    p.descripcion                               as producto,
    coalesce(f.descripcion, 'DESCONOCIDO')      as familia,
    coalesce(m.descripcion, 'DESCONOCIDO')      as marca,
    coalesce(pr.razon_social, 'DESCONOCIDO')    as proveedor,
    p.unidades_por_bulto,
    p.peso_kg,
    (p.id = 997 or p.descripcion = 'DESCONOCIDO') as es_comodin,
    p.activo
from limpio.producto p
left join limpio.familia_producto f
    on f.id = p.familia_id
left join limpio.marca m
    on m.id = p.marca_id
left join limpio.proveedor pr
    on pr.id = p.proveedor_id
order by p.id;

create index ix_dw_dim_producto_familia   on dw.dim_producto (familia);
create index ix_dw_dim_producto_marca     on dw.dim_producto (marca);
create index ix_dw_dim_producto_proveedor on dw.dim_producto (proveedor);

