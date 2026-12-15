-- ============================================================================
-- sql/dw/00_ipc.sql
-- Tabla auxiliar con el índice IPC mensual del INDEC (2024-01 a 2025-12).
-- `src/build_dw.py` carga `sql/dw/ipc_indec_2024_2025.csv` en esta tabla antes
-- de construir `dw.dim_fecha`.
-- ============================================================================

create schema if not exists dw;

drop table if exists dw.ipc cascade;

create table dw.ipc (
    mes                     char(7)       not null,
    variacion_mensual_pct   numeric(6,2)  not null,
    indice_base_dic2023_100 numeric(10,4) not null,
    constraint pk_dw_ipc primary key (mes),
    constraint ck_dw_ipc_indice_pos check (indice_base_dic2023_100 > 0)
);

