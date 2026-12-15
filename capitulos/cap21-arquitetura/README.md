# Capítulo 21 — Arquitetura de aplicações com IA

**Laboratório 21:** trocar de provedor sem mexer nas regras de
negócio. O extrator de pedidos do capítulo 10 roda, sem mudar uma
linha, atrás de uma pilha de provedores: cache, roteador com
reserva e disjuntor, adaptadores de OpenAI, Anthropic e Ollama.
Duas empresas usam o mesmo serviço com regras diferentes, e a
auditoria guarda quem pediu o quê sem guardar o conteúdo.

```bash
uv sync
uv run pytest -q
uv run python -m cap21.trocar      # 4 provedores, mesmos destinos
uv run python -m cap21.falhas      # provedor cai: reserva e cache
uv run python -m cap21.semantico --limiar 0.8
```

Nada sai da máquina. Os adaptadores são os do capítulo 9 e usam os
SDKs de verdade, mas a rede é falsa (`httpx.MockTransport`): o
"servidor" responde com os textos gravados do capítulo 10, que
foram escritos à mão para testar o arnês e não são saída de modelo.

Para o cache semântico com o modelo de embeddings real (baixa o
modelo do capítulo 13 na primeira vez):

```bash
uv sync --extra local
AURORA_EMBEDDINGS=local uv run python -m cap21.semantico --limiar 0.78
```

- `src/cap21/roteador.py`: rotas, nome lógico de modelo, reserva e
  disjuntor.
- `src/cap21/cache.py`: cache exato (SQLite, por empresa, com
  validade) e cache semântico (com limiar).
- `src/cap21/empresas.py`: configuração por empresa, contexto
  vindo da autenticação e auditoria isolada.
- `src/cap21/pilha.py` e `src/cap21/servico.py`: a montagem.
- `src/cap21/fio.py`: servidores falsos no formato de cada API.
- `dados/empresas.yaml`: Aurora (nuvem, com reserva) e Boreal
  (dados não saem: só modelo local).
