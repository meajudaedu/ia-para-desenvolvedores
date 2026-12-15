# Capítulo 18 — Frameworks de agentes

**Laboratório 18:** o agente de suporte do capítulo 17 em duas
versões com framework, ao lado da versão sem framework. As três
seguem os mesmos roteiros escritos à mão, para que a comparação
seja do código em volta e não do modelo.

- `src/cap18/com_pydantic_ai.py`: PydanticAI 2.81. O framework
  dá o ciclo, os limites de uso e as saídas tipadas; o freio de
  repetição, a compactação e o rastro entram como ganchos.
- `src/cap18/com_langgraph.py`: LangGraph 1.3. O ciclo vira um
  grafo de três nós (pensar, agir, aprovar), com checkpoint a
  cada passo e pausa para aprovação humana.
- `src/cap18/roteiro.py`: os roteiros do capítulo 17 no formato
  do PydanticAI (`FunctionModel`).
- `src/cap18/atender.py` e `aprovar.py`: linha de comando.

```bash
uv sync
uv run pytest -q
uv run python -m cap18.atender --versao sem --chamado email
uv run python -m cap18.atender --versao pydantic-ai --chamado email
uv run python -m cap18.atender --versao langgraph --chamado credito
uv run python -m cap18.aprovar credito --decisao "aprovada por lucas"
```

A versão LangGraph grava os checkpoints em `checkpoints.sqlite`;
apague o arquivo para recomeçar. A linha de comando e os testes
desligam o aviso de abertura e a consulta de versão que o
PydanticAI faz na rede (`PYDANTIC_AI_NO_BANNER` e
`PYDANTIC_AI_NO_VERSION_CHECK`).

Respostas dos exercícios em `solucoes/README.md`.
