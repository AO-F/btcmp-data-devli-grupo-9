#!/usr/bin/env bash
# Descarga el dataset desde S3 y lo carga en el schema `sucio` de RDS.
# Se corre desde la EC2, que tiene el rol de IAM ec2-distribudata-s3-lectura.
#
# Uso (desde la raíz del repo):
#   set -a && source .env && set +a
#   ./scripts/cargar_dataset.sh
#
# ATENCIÓN: borra y vuelve a crear el schema `sucio`.
#
# Zona horaria: las fechas con hora del dataset vienen sin zona (por ejemplo
# '2024-01-02 08:32:00') y son hora argentina. Postgres las interpreta en la
# zona de la sesión, y la de RDS por defecto es UTC: sin esto quedarían
# corridas 3 horas. Por eso el script fija la zona de la carga y además la deja
# como predeterminada de la base, para psql, los scripts y Metabase.
# El `alter database` requiere el usuario dueño de la base (el maestro).
set -euo pipefail

ZONA="America/Argentina/Buenos_Aires"
export PGTZ="${ZONA}"

: "${S3_BUCKET:?Falta S3_BUCKET en el .env}"
: "${PGHOST:?Falta PGHOST en el .env}"
KEY="${S3_DATASET_KEY:-distribudata_dataset.zip}"
DESTINO="${HOME}/distribudata_dataset"

echo ">> Descargando s3://${S3_BUCKET}/${KEY}"
aws s3 cp "s3://${S3_BUCKET}/${KEY}" "${HOME}/${KEY}"
rm -rf "${DESTINO}"
unzip -q "${HOME}/${KEY}" -d "${HOME}"

CONN="host=${PGHOST} port=${PGPORT:-5432} dbname=${PGDATABASE:-distribudata} user=${PGUSER:-postgres} sslmode=${PGSSLMODE:-require}"

echo ">> Zona horaria de la base: ${ZONA}"
psql "${CONN}" -v ON_ERROR_STOP=1 -q -c "alter database ${PGDATABASE:-distribudata} set timezone to '${ZONA}';"

"${DESTINO}/cargar.sh" "${CONN}"

echo ">> Verificación (esperado: pedido 243860, pedido_detalle 1521419; primera visita 2024-01-02 08:06:00-03)"
psql "${CONN}" -At -c "select 'pedido', count(*) from sucio.pedido union all select 'pedido_detalle', count(*) from sucio.pedido_detalle union all select 'primera visita', min(fecha_hora)::text from sucio.visita;"
