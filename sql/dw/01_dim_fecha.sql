-- ============================================================================
-- sql/dw/01_dim_fecha.sql
-- Dimensión tiempo conformada (2024-01-01 a 2025-12-31, 731 días) con el
-- índice IPC mensual del INDEC y el factor deflactor a pesos de dic-2025.
-- Excluye fechas fuera de 2024-2025 (como los registros sueltos de 2026-01-01).
-- ============================================================================

drop table if exists dw.dim_fecha cascade;

create table dw.dim_fecha (
    fecha                     date          not null,
    anio                      smallint      not null,
    trimestre                 smallint      not null,
    mes                       smallint      not null,
    anio_mes                  char(7)       not null,
    primer_dia_mes            date          not null,
    es_primer_dia_mes         boolean       not null,
    nombre_mes                varchar(15)   not null,
    dia_semana                smallint      not null,
    es_habil_comercial        boolean       not null,
    ipc_indice                numeric(10,4) not null,
    factor_a_dic2025          numeric(10,6) not null,
    es_comparable_yoy         boolean       not null,
    tiene_ventana_3m_completa boolean       not null,
    constraint pk_dw_dim_fecha primary key (fecha)
);

insert into dw.dim_fecha (
    fecha,
    anio,
    trimestre,
    mes,
    anio_mes,
    primer_dia_mes,
    es_primer_dia_mes,
    nombre_mes,
    dia_semana,
    es_habil_comercial,
    ipc_indice,
    factor_a_dic2025,
    es_comparable_yoy,
    tiene_ventana_3m_completa
)
with ipc_base as (
    select indice_base_dic2023_100 as ipc_dic2025
    from dw.ipc
    where mes = '2025-12'
)
select
    d::date                                                          as fecha,
    extract(year from d)::smallint                                   as anio,
    extract(quarter from d)::smallint                                as trimestre,
    extract(month from d)::smallint                                  as mes,
    to_char(d, 'YYYY-MM')                                            as anio_mes,
    date_trunc('month', d)::date                                     as primer_dia_mes,
    (extract(day from d)::int = 1)                                   as es_primer_dia_mes,
    (array[
        'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
    ])[extract(month from d)::int]                                   as nombre_mes,
    extract(isodow from d)::smallint                                 as dia_semana,
    (extract(isodow from d)::int between 1 and 6)                    as es_habil_comercial,
    i.indice_base_dic2023_100                                        as ipc_indice,
    round((b.ipc_dic2025 / i.indice_base_dic2023_100)::numeric, 6)   as factor_a_dic2025,
    (extract(year from d)::int = 2025)                               as es_comparable_yoy,
    (d::date >= date '2024-04-01')                                   as tiene_ventana_3m_completa
from generate_series(date '2024-01-01', date '2025-12-31', interval '1 day') as d
cross join ipc_base b
join dw.ipc i
    on i.mes = to_char(d, 'YYYY-MM')
order by d::date;

create index ix_dw_dim_fecha_anio_mes     on dw.dim_fecha (anio_mes);
create index ix_dw_dim_fecha_primer_dia   on dw.dim_fecha (primer_dia_mes);
create index ix_dw_dim_fecha_anio_mes_num on dw.dim_fecha (anio, mes);

