#!/usr/bin/env bash
# O ensaio do projeto: três implantações, um portão fechado, uma
# versão com defeito revertida sozinha e uma reversão manual.
# Uso: BUILD_OPCOES="..." ./ensaio.sh   (deixa tudo no ar no fim)
set -euo pipefail
cd "$(dirname "$0")"
./criar-segredos.sh >/dev/null
porta="${PORTA:-8026}"
chamar() {   # chamar <empresa> <pergunta>
  curl -s -H "Authorization: Bearer $(cat "segredos/chave-$1.txt")" \
    -H "Content-Type: application/json" \
    -d "{\"pergunta\": \"$2\"}" \
    "http://127.0.0.1:$porta/v1/perguntar" \
    | python3 -c "import json,sys; d=json.load(sys.stdin);
print(f\"  $1: {d['situacao']}: {d['resposta'][:56]}\")"
}
versao() {
  curl -s "http://127.0.0.1:$porta/versao"; echo
}
uso() {   # quantas perguntas a Cerrado já fez no mês
  curl -s -H "Authorization: Bearer $(cat segredos/chave-cerrado.txt)" \
    "http://127.0.0.1:$porta/v1/uso?mes=$(date +%Y-%m)" \
    | python3 -c "import json,sys; d=json.load(sys.stdin);
print('  perguntas da cerrado no mês:', d[0]['perguntas'] if d else 0)"
}

echo "== 1. primeira versão"
./implantar.sh 1.0.0
versao
chamar cerrado "Qual é o valor do vale-alimentação por dia?"
chamar boreal "Qual é o valor do vale-alimentação por dia?"
uso
echo "== 2. versão nova, mesmo prompt"
./implantar.sh 1.1.0
versao
chamar cerrado "A empresa paga auxílio-creche?"
uso
echo "== 3. prompt v2: o portão barra antes do build"
PROMPT_VERSAO=2 ./implantar.sh 1.2.0 || echo "  (saída $?)"
versao
echo "== 4. versão com defeito: volta sozinha"
FALHA_PROPOSITAL=1 ./implantar.sh 1.2.1 || echo "  (saída $?)"
versao
uso
echo "== 5. reversão manual para a anterior"
./reverter.sh
versao
uso
