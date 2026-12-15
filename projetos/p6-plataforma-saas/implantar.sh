#!/usr/bin/env bash
# Uso: [PROMPT_VERSAO=2] ./implantar.sh <versão>
# Versão nova: passa pelo portão (conjunto dourado de cada
# empresa), constrói, sobe e espera o health check. Se não ficar
# saudável, volta sozinho para a versão que estava no ar.
set -euo pipefail
cd "$(dirname "$0")"
nova="$1"
espera="${ESPERA:-90}"
est="${ESTADO:-estado}"
mkdir -p "$est"
anterior="$(cat "$est/atual" 2>/dev/null || true)"

if ! docker image inspect "aurora-plataforma:$nova" \
    >/dev/null 2>&1; then
  # Imagem que já existe já passou pelo portão quando nasceu.
  echo "portão: responder-empresa v${PROMPT_VERSAO:-1}"
  if ! uv run --quiet python -m p6.portao \
      --versao "${PROMPT_VERSAO:-1}"; then
    echo "barrado: $nova não foi construída nem implantada" >&2
    exit 1
  fi
  if ! ./construir.sh "$nova" > "$est/build.log" 2>&1; then
    tail -20 "$est/build.log" >&2
    exit 1
  fi
  echo "construída aurora-plataforma:$nova"
fi

subir() {
  VERSAO="$1" docker compose --progress quiet up -d --wait \
    --wait-timeout "$espera" plataforma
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
VERSAO="$nova" docker compose logs --tail 3 plataforma >&2 || true
if [ -n "$anterior" ]; then
  subir "$anterior"
  echo "revertido para $anterior" >&2
fi
exit 1
