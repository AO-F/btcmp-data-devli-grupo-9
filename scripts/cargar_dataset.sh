#!/usr/bin/env bash
# Descarga el dataset desde S3 y lo carga en el schema `sucio` de RDS.
# Se corre desde la EC2, que tiene el rol de IAM ec2-distribudata-s3-lectura.
#
# Uso (desde la raíz del repo):
#   set -a && source .env && set +a
#   ./scripts/cargar_dataset.sh
#
# ATENCIÓN: borra y vuelve a crear el schema `sucio`.
set -euo pipefail

: "${S3_BUCKET:?Falta S3_BUCKET en el .env}"
: "${PGHOST:?Falta PGHOST en el .env}"
KEY="${S3_DATASET_KEY:-distribudata_dataset.zip}"
DESTINO="${HOME}/distribudata_dataset"

echo ">> Descargando s3://${S3_BUCKET}/${KEY}"
aws s3 cp "s3://${S3_BUCKET}/${KEY}" "${HOME}/${KEY}"
rm -rf "${DESTINO}"
unzip -q "${HOME}/${KEY}" -d "${HOME}"

CONN="host=${PGHOST} port=${PGPORT:-5432} dbname=${PGDATABASE:-distribudata} user=${PGUSER:-postgres} sslmode=${PGSSLMODE:-require}"
"${DESTINO}/cargar.sh" "${CONN}"

echo ">> Verificación (esperado: pedido 243860, pedido_detalle 1521419)"
psql "${CONN}" -At -c "select 'pedido', count(*) from sucio.pedido union all select 'pedido_detalle', count(*) from sucio.pedido_detalle;"
