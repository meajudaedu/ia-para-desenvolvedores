# Projeto 3 — Chatbot sobre documentação própria

Chatbot do manual do colaborador da Distribuidora Aurora, montado
sobre os laboratórios 13, 14 e 22: índice incremental, busca
híbrida com o público do perfil, reescrita da pergunta de
seguimento, respostas com citação conferida, "não encontrei" em
quatro portas, auditoria de cada turno, avaliação dos usuários,
relatório de lacunas para o RH e um portão de metas no conjunto
dourado.

## Rodar

```bash
uv sync
uv run pytest -q                       # 19 testes
uv run python -m p3.avaliar            # conjunto dourado e portão
uv run python -m p3.avaliar --calibrar # tabela do limiar
uv run python -m p3.custo              # custo por pergunta e por mês
uv run python -m p3.indexar            # índice em trabalho/p3.sqlite
uv run python -m p3.perguntar "Posso dividir minhas férias em três partes?" \
    "E até quando eu preciso avisar?"
uv run python -m p3.lacunas            # o que o manual não responde
uv run uvicorn p3.api:app              # API (tokens em dados/usuarios.yaml)
```

Sem `AURORA_PROVEDOR`, as respostas vêm de gravações escritas à
mão: as do capítulo 22 (`capitulos/cap22-avaliacao/dados/respostas/v1.yaml`)
e as reescritas de `dados/condensacoes.yaml`. Busca, limiar,
permissões, citações, auditoria e métricas rodam de verdade. Com
um provedor real, defina `AURORA_PROVEDOR`, `AURORA_MODELO` e, se
quiser um modelo mais barato para a reescrita,
`AURORA_MODELO_BARATO`. O limiar (0,20) foi calibrado para o
embedder simulado; com outro embedder, rode `--calibrar` de novo.

## Critérios de conclusão

- Portão de `dados/metas.yaml` passando: nenhum vazamento,
  nenhum número sem fonte, todas as perguntas fora do manual ou
  restritas recusadas, 90% das respondíveis respondidas, 80% das
  respondidas com todos os fatos.
- Um colaborador nunca recebe pedaço do guia do gestor, nem por
  pergunta de seguimento, nem com a busca quebrada (testes).
