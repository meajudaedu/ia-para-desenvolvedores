#!/usr/bin/env bash
# Uso: ./construir.sh <versão>
# Constrói aurora-painel:<versão> a partir da pasta capitulos/.
# BUILD_OPCOES acrescenta opções ao docker build (proxy, CA).
set -euo pipefail
cd "$(dirname "$0")"
versao="$1"
# shellcheck disable=SC2086
docker build ${BUILD_OPCOES:-} \
  -f Dockerfile --build-arg VERSAO="$versao" \
  -t "aurora-painel:$versao" ..
