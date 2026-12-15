#!/usr/bin/env bash
# Cópia do banco em formato próprio do pg_dump, com data no nome.
set -euo pipefail
cd "$(dirname "$0")"
umask 077                 # o backup tem os dados: só o dono lê
mkdir -p backups
arq="backups/aurora-$(date +%Y%m%d-%H%M%S).dump"
VERSAO="$(cat "${ESTADO:-estado}/atual")"
export VERSAO
docker compose exec -T banco \
  pg_dump -U aurora -d aurora --format=custom > "$arq"
echo "$arq"
