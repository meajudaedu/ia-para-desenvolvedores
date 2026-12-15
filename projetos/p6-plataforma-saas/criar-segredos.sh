#!/usr/bin/env bash
# Gera, uma vez, os segredos da plataforma: a chave de
# administrador, as senhas dos três papéis do banco (as URLs vão
# prontas em arquivos) e as chaves de API de exemplo. Nada disso
# vai para o Git nem para a imagem.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p segredos && chmod 700 segredos
novo() { python3 -c "import secrets; print(secrets.token_hex(16))"; }
if [ ! -s segredos/admin_chave.txt ]; then
  novo > segredos/admin_chave.txt
  echo "criado segredos/admin_chave.txt"
fi
if [ ! -s segredos/banco_dono_senha.txt ]; then
  novo > segredos/banco_dono_senha.txt
  base="@postgres:5432/aurora"
  echo "postgresql://aurora:$(cat segredos/banco_dono_senha.txt)$base" \
    > segredos/banco_dono.txt
  echo "postgresql://plataforma_app:$(novo)$base" \
    > segredos/banco_app.txt
  echo "postgresql://plataforma_painel:$(novo)$base" \
    > segredos/banco_painel.txt
  echo "criados segredos/banco_*.txt"
fi
# Uma chave por usuário: o portal de cada empresa, os atendentes
# e duas pessoas do ERP da Aurora (vendedora e gerente).
for par in aurora:portal-aurora boreal:portal-boreal \
    cerrado:portal-cerrado aurora:atendente-aurora \
    boreal:atendente-boreal aurora:marina aurora:helena; do
  empresa="${par%%:*}"; usuario="${par#*:}"
  arq="segredos/chave-$usuario.txt"
  [ -s "$arq" ] && continue
  uv run --quiet python -m p6.emitir "$empresa" "$usuario" \
    --chaves segredos/chaves.json > "$arq"
  chmod 600 "$arq"
  echo "criado $arq"
done
# O serviço roda como o usuário 10001 e o PostgreSQL como o 999:
# os arquivos montados precisam ser legíveis por eles. A pasta
# 700 protege no host.
chmod 644 segredos/admin_chave.txt segredos/chaves.json \
  segredos/banco_*.txt
