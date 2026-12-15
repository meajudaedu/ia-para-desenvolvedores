# Capítulo 24 — Custos e viabilidade econômica

**Laboratório 24:** painel de consumo e custo por usuário e por
empresa. Um registro em PostgreSQL com uma linha por chamada ao
modelo (empresa, usuário, funcionalidade, processo, quatro tipos
de token e custo), um mês simulado das três empresas, a API do
painel (FastAPI), a viabilidade de cada cliente e os controles de
orçamento, limite de taxa e roteamento.

```bash
make up                          # na raiz: PostgreSQL do cap. 13
uv sync
set -a; . ../../.env; set +a     # DATABASE_URL
uv run pytest -q
uv run python -m cap24.simular
uv run python -m cap24.relatorio
uv run python -m cap24.relatorio --empresa cerrado
uv run python -m cap24.relatorio --viabilidade
uv run python -m cap24.relatorio --roteamento
uv run python -m cap24.relatorio --controles
PAINEL_CHAVE=troque uv run uvicorn cap24.painel:app --port 8024
```

Sem chave de API. Os preços em `dados/precos.toml` foram copiados
das páginas oficiais em 15/12/2026 (confira antes de usar). O
consumo é simulado com semente fixa, e os números do negócio em
`dados/negocio.toml` (custos fixos, mensalidades, minutos
poupados, cotação do dólar) são fictícios.

- `src/cap24/precos.py`: tabela de preços, conta da chamada e
  normalização do `usage` da OpenAI.
- `src/cap24/consumo.py`: esquema, gravação com COPY e consultas.
- `src/cap24/simular.py`: novembro de 2026, com o laço do dia 21.
- `src/cap24/viabilidade.py`: estimativa, custo total e retorno.
- `src/cap24/controles.py`: orçamento, limite de taxa por empresa
  e roteamento por tarefa.
- `src/cap24/painel.py` e `relatorio.py`: o painel na API e no
  terminal.

Sem `DATABASE_URL`, os três testes que usam o banco são pulados.
As respostas dos exercícios estão em `solucoes/`.
