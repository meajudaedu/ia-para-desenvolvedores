#!/usr/bin/env bash
# O ensaio do projeto: implantação com PostgreSQL e migração, os
# três serviços pela API, um portão fechado, uma versão com
# defeito revertida sozinha e uma reversão manual.
# Uso: BUILD_OPCOES="..." ./ensaio.sh   (deixa tudo no ar no fim)
set -euo pipefail
cd "$(dirname "$0")"
./criar-segredos.sh >/dev/null
url="http://127.0.0.1:${PORTA:-8026}"
api() {   # api <usuário> <rota> [json]
  local chave; chave="$(cat "segredos/chave-$1.txt")"
  if [ $# -gt 2 ]; then
    curl -s -H "Authorization: Bearer $chave" \
      -H "Content-Type: application/json" -d "$3" "$url$2"
  else
    curl -s -H "Authorization: Bearer $chave" "$url$2"
  fi
}
mostrar() { python3 -c "import json,sys; d=json.load(sys.stdin); $1"; }
pergunta() {   # pergunta <empresa> <texto>
  api "portal-$1" /v1/perguntar "{\"pergunta\": \"$2\"}" | mostrar \
    "print(f\"  $1: {d['situacao']}: {d['resposta'][:50]}\")"
}
versao() { curl -s "$url/versao"; echo; }
uso() {   # chamadas da Cerrado no mês
  api portal-cerrado "/v1/uso?mes=$(date +%Y-%m)" | mostrar \
    "print('  chamadas da cerrado no mês:',
      d[0]['chamadas'] if d else 0)"
}

echo "== 1. primeira versão (PostgreSQL, migração, serviço)"
./implantar.sh 1.0.0
versao
pergunta cerrado "Qual é o valor do vale-alimentação por dia?"
pergunta boreal "Qual é o valor do vale-alimentação por dia?"
uso
echo "== 2. atendimento da Boreal: chamado, fila, aprovação"
api portal-boreal /v1/atendimento/chamados '{"referencia": "B-302",
  "cliente": "Padaria Serra Fina",
  "texto": "Meu boleto venceu semana passada. Como pego outro?"}' \
  | mostrar "print('  aceito:', d)"
for _ in $(seq 20); do   # o trabalhador roda dentro do serviço
  sit="$(api atendente-boreal /v1/atendimento/chamados \
    | mostrar "print(d[-1]['situacao'] if d else '')")"
  [ "$sit" != "None" ] && [ -n "$sit" ] && break
  sleep 1
done
api atendente-boreal /v1/atendimento/chamados | mostrar \
  "c=d[-1]; print(f\"  rascunho {c['situacao']}: {c['rascunho'][:44]}\")"
api atendente-aurora /v1/atendimento/chamados | mostrar \
  "print('  a Aurora vê', len(d), 'chamados')"
id_="$(api atendente-boreal /v1/atendimento/chamados \
  | mostrar "print(d[-1]['id'])")"
api atendente-boreal "/v1/atendimento/chamados/$id_/aprovar" '{}' \
  | mostrar "print('  aprovado por', d['aprovado_por'])"
echo "== 3. assistente do ERP: o papel vem da chave"
titulos="Como estão os títulos do Supermercado Bom Preço?"
for quem in marina helena; do
  api "$quem" /v1/erp/conversar "{\"pedido\": \"$titulos\"}" \
    | mostrar "print('  $quem:', d.get('situacao', d))"
done
api portal-cerrado /v1/erp/conversar "{\"pedido\": \"$titulos\"}" \
  | mostrar "print('  cerrado:', d['detail'])"
echo "== 4. versão nova, mesmo prompt"
./implantar.sh 1.1.0
versao
pergunta cerrado "A empresa paga auxílio-creche?"
api atendente-boreal /v1/atendimento/chamados | mostrar \
  "print('  chamados da Boreal depois da troca:', len(d))"
uso
echo "== 5. prompt v2: o portão barra antes do build"
PROMPT_VERSAO=2 ./implantar.sh 1.2.0 || echo "  (saída $?)"
versao
echo "== 6. versão com defeito: volta sozinha"
FALHA_PROPOSITAL=1 ./implantar.sh 1.2.1 || echo "  (saída $?)"
versao
uso
echo "== 7. reversão manual para a anterior"
./reverter.sh
versao
uso
