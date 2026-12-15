# Capítulo 17 — Agentes de inteligência artificial

**Laboratório 17:** agente de suporte técnico sem framework. Ele
atende chamados da fila sistema com seis ferramentas (quatro de
leitura e duas que encerram), um limite de passos, um orçamento
de tokens, um freio para chamadas repetidas, notas próprias que
sobrevivem à compactação do histórico e um rastro JSONL de cada
ação. Nada que ele faz muda a produção.

```bash
uv sync
uv run pytest -q
uv run python -m cap17.atender --chamado credito
uv run python -m cap17.atender --chamado email
uv run python -m cap17.atender --chamado portal
uv run python -m cap17.atender --chamado email --sem-compactar
uv run python -m cap17.rastro rastros/email.jsonl
```

Sem `AURORA_PROVEDOR`, os passos vêm de `roteiros.py`, escritos à
mão (não são saídas de modelo). Com um provedor configurado:

```bash
export AURORA_PROVEDOR=anthropic AURORA_MODELO=...
uv run python -m cap17.atender --texto "o boleto do cliente 12 \
não foi registrado"
```

- `dados/operacao.json`: retrato simulado dos serviços e logs.
- `src/cap17/ferramentas.py`: ferramentas, argumentos e a bancada.
- `src/cap17/agente.py`: o ciclo, os limites, a compactação e o
  rastro.
- `src/cap17/roteiros.py`: os três chamados de exemplo.
- `src/cap17/atender.py` e `rastro.py`: linha de comando.

Respostas dos exercícios em `solucoes/README.md`.
