#!/usr/bin/env bash
# Gera a chave de administrador e uma chave de API por empresa,
# uma vez. Nada disso vai para o Git nem para a imagem.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p segredos && chmod 700 segredos
if [ ! -s segredos/admin_chave.txt ]; then
  python3 -c "import secrets; print(secrets.token_urlsafe(24))" \
    > segredos/admin_chave.txt
  echo "criado segredos/admin_chave.txt"
fi
for empresa in aurora boreal cerrado; do
  arq="segredos/chave-$empresa.txt"
  [ -s "$arq" ] && continue
  uv run --quiet python -m p6.emitir "$empresa" "portal-$empresa" \
    --chaves segredos/chaves.json > "$arq"
  chmod 600 "$arq"
  echo "criado $arq"
done
# O serviço roda como o usuário 10001: os dois arquivos montados
# precisam ser legíveis por ele. A pasta 700 protege no host.
chmod 644 segredos/admin_chave.txt segredos/chaves.json
