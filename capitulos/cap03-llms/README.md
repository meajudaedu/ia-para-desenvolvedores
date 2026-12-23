# Capítulo 3 — Como funcionam as LLMs

**Laboratório 3:** bancada de parâmetros de geração e de consumo de tokens.
No livro: páginas 38 a 52.

**Pré-requisitos:** Python 3.14, `uv` e pelo menos um provedor para a medição real. Sem chave de API,
use o Ollama (instalação na página 72 do livro).

```bash
cd capitulos/cap03-llms
uv sync --extra provedores
uv run pytest -q                   # sem chave de API
set -a; . ../../.env; set +a       # carrega o .env neste terminal
uv run python -m cap03.bancada --provedor ollama --modelo <local> --temperaturas 0,0.7,1.2
uv run python -m cap03.bancada --idiomas --provedor <provedor> --modelo <modelo>
```

**Resultado esperado:** `5 passed` nos testes. A bancada mostra tokens, tempo e variação das respostas
e grava um `resultados.csv`. Os números mudam conforme o modelo.

- `src/cap03/bancada.py`: a bancada.
- `../../comum/python/src/aurora_ia/adaptadores.py`: OpenAI, Anthropic e Ollama atrás do mesmo contrato.
- `solucoes/`: respostas dos exercícios (páginas 652 e 653 do livro).
