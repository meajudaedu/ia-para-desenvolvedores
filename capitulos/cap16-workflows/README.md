# Capítulo 16 — Workflows inteligentes

**Laboratório 16:** triagem dos chamados do portal da Aurora, em
código (FastAPI, fila no SQLite e trabalhador) e no n8n 3.6.4. O
webhook confere a assinatura, grava e responde 202; o trabalhador
decide a fila em cascata (regra, TF-IDF do capítulo 15 e, se
quiser, um modelo de linguagem); o que fica abaixo do limiar vai
para revisão humana.

```bash
uv sync
uv run pytest -q
uv run python -m cap16.avaliar          # limiar x cobertura x acerto
export AURORA_WEBHOOK_SEGREDO=... AURORA_TRIAGEM_TOKEN=...
uv run uvicorn --factory cap16.api:do_ambiente --port 8016
uv run python -m cap16.portal --quantos 20      # outro terminal
uv run python -m cap16.trabalhador --uma-vez
uv run python -m cap16.revisar
uv run python -m cap16.revisar portal:P-1017 --fila sistema --por lucas
```

Guarde os valores no `.env` da raiz. Em cada terminal novo, carregue o arquivo antes de rodar:
`set -a; . ../../.env; set +a`. A versão no n8n usa também `AURORA_N8N_WEBHOOK_TOKEN` e pede o
`envsubst` (pacote gettext), que lê as variáveis do terminal, e não o `.env`.

- `src/cap16/banco.py`: tabelas; chamado e tarefa na mesma transação.
- `src/cap16/regras.py`: regras fixas de fila e de prioridade.
- `src/cap16/classificador.py`: a cascata e a segunda opinião
  (prompt `triar-chamado` v1).
- `src/cap16/fila.py`: posse por prazo, repetição com espera,
  tarefa morta depois de cinco tentativas.
- `src/cap16/central.py`: destino com chave de idempotência.
- `src/cap16/triagem.py`: um passo do workflow.
- `src/cap16/api.py`: webhook com HMAC e os serviços do n8n.
- `n8n/triagem-de-chamados.json`: o mesmo fluxo no n8n.

## O fluxo no n8n

```bash
# na raiz do repositório, com o .env preenchido
envsubst < capitulos/cap16-workflows/n8n/credenciais.modelo.json \
  > capitulos/cap16-workflows/n8n/credenciais.json
docker compose --profile automacao up -d n8n
docker compose exec n8n n8n import:credentials \
  --input=/importar/credenciais.json
docker compose exec n8n n8n import:workflow \
  --input=/importar/triagem-de-chamados.json
docker compose exec n8n n8n publish:workflow --id=triagem16
```

A API precisa aceitar conexões vindas do contêiner. No Linux,
suba-a com `--host 0.0.0.0` só na sua máquina de laboratório; no
macOS e no Windows, `host.docker.internal` alcança o `127.0.0.1`.
O `credenciais.json` gerado está no `.gitignore`.
