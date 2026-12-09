-- ============================================================================
-- sql/00_schemas.sql
-- Crea los schemas dw y auditoria (limpio lo crea sql/transaccional/ddl_limpio.sql), las tablas de trazabilidad de
-- limpieza y los permisos base para el rol de solo lectura de Metabase.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS auditoria;

-- Registro de filas irrecuperables descartadas durante la limpieza
CREATE TABLE IF NOT EXISTS auditoria.descartes (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tabla           varchar(60)  NOT NULL,
    registro_id     varchar(80),
    motivo          varchar(150) NOT NULL,
    detalle         text,
    fecha_proceso   timestamptz  NOT NULL DEFAULT now()
);

-- Mapas id_viejo -> id_bueno para reasignar FKs de maestros deduplicados
CREATE TABLE IF NOT EXISTS auditoria.mapa_duplicados (
    entidad         varchar(50) NOT NULL,
    id_viejo        bigint      NOT NULL,
    id_bueno        bigint      NOT NULL,
    PRIMARY KEY (entidad, id_viejo)
);

-- Rol de solo lectura para Metabase (Fase 10):
-- Reemplazar 'CAMBIAR_PASSWORD_LARGA_METABASE_RO' al ejecutar en RDS.
-- DO $$
-- BEGIN
--     IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'metabase_ro') THEN
--         CREATE ROLE metabase_ro LOGIN PASSWORD 'CAMBIAR_PASSWORD_LARGA_METABASE_RO';
--     END IF;
-- END
-- $$;
-- GRANT CONNECT ON DATABASE distribudata TO metabase_ro;
-- GRANT USAGE ON SCHEMA dw TO metabase_ro;
-- GRANT SELECT ON ALL TABLES IN SCHEMA dw TO metabase_ro;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA dw GRANT SELECT ON TABLES TO metabase_ro;

