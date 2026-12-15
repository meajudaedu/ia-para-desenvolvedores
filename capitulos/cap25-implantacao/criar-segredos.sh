#!/usr/bin/env bash
# Gera os segredos locais uma vez. Nunca vão para o Git nem para
# a imagem. Em produção, venha do cofre de segredos da empresa.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p segredos && chmod 700 segredos
for nome in banco_senha painel_chave; do
  arq="segredos/$nome.txt"
  [ -s "$arq" ] && continue
  python3 -c "import secrets; print(secrets.token_urlsafe(24))" \
    > "$arq"
  # O painel roda como o usuário 10001 do container: o arquivo
  # precisa ser legível por ele. A pasta 700 protege no host.
  chmod 644 "$arq"
  echo "criado $arq"
done
