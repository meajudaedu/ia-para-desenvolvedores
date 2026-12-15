#!/usr/bin/env bash
# Uso: ./restaurar.sh <arquivo.dump> [banco-destino]
# Restaura num banco separado (padrão: aurora_teste) para conferir
# que o backup funciona, sem tocar no banco de produção.
set -euo pipefail
cd "$(dirname "$0")"
arq="$1"; destino="${2:-aurora_teste}"
VERSAO="$(cat "${ESTADO:-estado}/atual")"
export VERSAO
psql() { docker compose exec -T banco psql -U aurora -qAt "$@"; }
psql -d aurora -c "DROP DATABASE IF EXISTS $destino"
psql -d aurora -c "CREATE DATABASE $destino"
docker compose exec -T banco pg_restore -U aurora \
  -d "$destino" --no-owner < "$arq"
psql -d "$destino" -c "SELECT count(*) FROM consumo"
