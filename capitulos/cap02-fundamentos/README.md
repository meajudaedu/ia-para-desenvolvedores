# Capítulo 2 — Os fundamentos da inteligência artificial

**Laboratório 2:** classificador de chamados com scikit-learn, comparado a uma LLM.
No livro: páginas 26 a 37.

**Pré-requisitos:** Python 3.14 e `uv`. A parte com LLM pede um provedor (Ollama ou uma chave de API).

```bash
cd capitulos/cap02-fundamentos
uv sync
uv run pytest -q                 # sem chave de API
uv run python -m cap02.comparar  # mede o classificador tradicional
```

**Resultado esperado:** `5 passed` nos testes. Na comparação, acurácia de 1,000 na divisão aleatória
(com vazamento) e de 0,623 na divisão por frase-modelo.

Com um modelo de verdade:

```bash
AURORA_PROVEDOR=ollama AURORA_MODELO=<seu-modelo> uv run python -m cap02.comparar --llm 167
```

- `src/cap02/dados.py`: leitura e divisão em treino e teste.
- `src/cap02/classificador_ml.py`: TF-IDF e regressão logística.
- `src/cap02/classificador_llm.py`: o mesmo problema com uma LLM.
- `src/cap02/comparar.py`: executa e mede os dois.
- `solucoes/`: respostas dos exercícios (página 652 do livro).
