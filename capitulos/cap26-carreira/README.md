# Capítulo 26 — O desenvolvedor como AI Engineer

**Laboratório 26:** proposta de IA para uma pequena empresa
(o Escritório Contábil Ipê, fictício) e plano de 30, 60 e 90
dias. O laboratório não tem sistema para construir: o produto é
um documento, conferido por critérios objetivos.

```bash
uv sync
uv run pytest -q
uv run python -m cap26.custo exemplo/ipe/volumes.toml
uv run python -m cap26.conferir exemplo/ipe/proposta.md
uv run python -m cap26.conferir exemplo/ipe/proposta-ruim.md
uv run python -m cap26.conferir --tipo plano exemplo/plano-lucas.md
```

- `modelos/`: modelos de proposta, de plano de 30, 60 e 90 dias e
  de README de portfólio (vão para o Apêndice D).
- `exemplo/ipe/`: diagnóstico, volumes, a proposta pronta e uma
  proposta ruim, para ver o conferidor reprovar.
- `exemplo/plano-lucas.md`: plano de carreira do Lucas.
- `src/cap26/custo.py`: custo mensal com a tabela de preços do
  capítulo 24 (consultada em 15/12/2026; confira antes de usar).
- `src/cap26/conferir.py`: confere seções, data dos preços,
  mitigação e dono de cada risco, linha de base e meta de cada
  indicador, entrega e critério de cada etapa e promessas
  absolutas.

Sem chave de API e sem rede. O escritório, as pessoas e os
números da entrevista são fictícios; os tokens por documento são
os medidos no Projeto 2.
