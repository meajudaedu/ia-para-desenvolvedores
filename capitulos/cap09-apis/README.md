# Capítulo 9 — Consumindo APIs de inteligência artificial

**Laboratório 9:** API intermediária entre o front-end e o
provedor de IA. A chave do provedor fica no servidor; o front-end
usa uma chave da aplicação, guardada só como hash. Tem limite de
tamanho, retry com espera, orçamento diário por empresa, registro
de consumo e resposta em fluxo (SSE).

```bash
uv sync --all-extras
uv run pytest -q                                   # sem chave de API
uv run python -m cap09.chaves nova aurora marina   # mostra a chave uma vez
AURORA_SIMULADO_TEXTO="A caixa de detergente neutro..." \
  uv run uvicorn cap09.principal:app --port 8009
```

Noutro terminal:

```bash
curl -s http://127.0.0.1:8009/v1/respostas \
  -H "Authorization: Bearer $AURORA_CHAVE" \
  -H "Content-Type: application/json" \
  -d '{"texto": "Quanto custa o detergente neutro?"}'
curl -N http://127.0.0.1:8009/v1/respostas/fluxo ...   # SSE
AURORA_API=http://127.0.0.1:8009 node cliente/perguntar.mjs "..."
```

Com um provedor real: `AURORA_PROVEDOR`, `AURORA_MODELO`, a chave
do provedor e, para o custo, `AURORA_PRECOS` apontando para uma
tabela de preços como `modelos/precos.example.toml`.

- `src/cap09/app.py`: rotas, autenticação, orçamento, retry e SSE.
- `src/cap09/chaves.py`: chaves da aplicação (só o hash em disco).
- `src/cap09/config.py`: modelo, limites, preços e origens (CORS).
- `cliente/perguntar.mjs`: cliente Node que lê o fluxo SSE.
- `laravel/`: a mesma API em Laravel 13 com o pacote `laravel/ai`.
  `bash laravel/instalar.sh` cria o projeto, copia os arquivos e
  roda os testes (precisa de PHP 8.3+ e Composer).
