#!/usr/bin/env bash
# Uso: ./implantar.sh <versão>
# Sobe a versão pedida e espera o health check. Se ela não ficar
# saudável, volta sozinho para a versão que estava no ar.
set -euo pipefail
cd "$(dirname "$0")"
nova="$1"
espera="${ESPERA:-60}"
est="${ESTADO:-estado}"
mkdir -p "$est"
anterior="$(cat "$est/atual" 2>/dev/null || true)"

docker image inspect "aurora-painel:$nova" >/dev/null 2>&1 \
  || ./construir.sh "$nova"

subir() {
  VERSAO="$1" docker compose up -d --wait \
    --wait-timeout "$espera" painel
}

echo "implantando $nova (no ar: ${anterior:-nenhuma})"
if subir "$nova"; then
  if [ "$anterior" != "$nova" ]; then
    echo "$anterior" > "$est/anterior"
  fi
  echo "$nova" > "$est/atual"
  echo "$(date -Is) $nova" >> "$est/historico"
  echo "ok: $nova no ar"
  exit 0
fi

echo "falhou: $nova não ficou saudável em ${espera}s" >&2
VERSAO="$nova" docker compose logs --tail 5 painel >&2 || true
if [ -n "$anterior" ]; then
  subir "$anterior"
  echo "revertido para $anterior" >&2
fi
exit 1
