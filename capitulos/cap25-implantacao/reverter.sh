#!/usr/bin/env bash
# Volta para a versão anterior registrada pelo implantar.sh.
set -euo pipefail
cd "$(dirname "$0")"
anterior="$(cat "${ESTADO:-estado}/anterior" 2>/dev/null || true)"
if [ -z "$anterior" ]; then
  echo "nenhuma versão anterior registrada" >&2
  exit 1
fi
exec ./implantar.sh "$anterior"
