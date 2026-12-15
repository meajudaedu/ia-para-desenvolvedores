# Capítulo 22 — Avaliação, testes e observabilidade

**Laboratório 22:** suíte de avaliação do assistente do manual
(capítulo 14). Mede recuperação, decisão de responder ou recusar,
fatos esperados, fundamentação das citações, latência e tokens;
compara uma versão nova do prompt com a base e fecha o portão
quando algo piora. Cada pergunta gera um rastro OpenTelemetry com
atributos `gen_ai.*`.

```bash
uv sync --extra local
uv run pytest -q
export AURORA_EMBEDDINGS=local
export AURORA_RERANKER_MODELO=BAAI/bge-reranker-v2-m3
uv run python -m cap22.avaliar --versao 1 --salvar-base bases/v1.json
uv run python -m cap22.avaliar --versao 2 --comparar bases/v1.json \
    --detalhes --juiz --rastro q06
```

Sem `AURORA_PROVEDOR`, o texto das respostas vem de
`dados/respostas/v1.yaml` e `v2.yaml`, e os vereditos do juiz vêm
de `prompts/juiz-fundamentacao/gravacoes/v1.yaml`. Tudo isso foi
escrito à mão para exercitar a suíte, com erros postos de
propósito na versão 2; não é saída de modelo. Recuperação, limiar,
métricas, rastros e portão rodam de verdade. Com um modelo real:

```bash
AURORA_PROVEDOR=ollama AURORA_MODELO=<modelo> \
  uv run python -m cap22.avaliar --versao 2 --comparar bases/v1.json
```

Para ver os rastros no Jaeger:

```bash
docker run -d --name jaeger -p 16686:16686 -p 4318:4318 \
  jaegertracing/jaeger:2.14.0
uv sync --extra local --extra otlp
uv run python -m cap22.avaliar --otlp http://127.0.0.1:4318/v1/traces
# abra http://127.0.0.1:16686, serviço assistente-do-manual
```

- `dados/dourado.yaml`: as 28 perguntas do capítulo 14 com os
  fatos que cada resposta precisa ter.
- `src/cap22/metricas.py`: posição da fonte, fatos e
  fundamentação (números conferidos contra a fonte citada).
- `src/cap22/suite.py`: roda o conjunto e resume.
- `src/cap22/portao.py`: o que conta como regressão.
- `src/cap22/juiz.py`: modelo como juiz e kappa contra rótulos
  humanos (`dados/rotulos-humanos.yaml`).
- `src/cap22/rastreio.py`: spans e atributos `gen_ai.*`.
- `bases/v1.json`: a base medida com MiniLM e bge-reranker.
