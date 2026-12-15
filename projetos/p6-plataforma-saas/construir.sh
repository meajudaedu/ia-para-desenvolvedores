#!/usr/bin/env bash
# Uso: [PROMPT_VERSAO=2] [FALHA_PROPOSITAL=1] ./construir.sh <versão>
# Constrói aurora-plataforma:<versão> a partir da raiz do repo.
# BUILD_OPCOES acrescenta opções ao docker build (proxy, CA).
set -euo pipefail
cd "$(dirname "$0")"
versao="$1"
# shellcheck disable=SC2086
docker build ${BUILD_OPCOES:-} \
  -f Dockerfile \
  --build-arg VERSAO="$versao" \
  --build-arg PROMPT_VERSAO="${PROMPT_VERSAO:-1}" \
  --build-arg FALHA_PROPOSITAL="${FALHA_PROPOSITAL:-}" \
  -t "aurora-plataforma:$versao" ../..
