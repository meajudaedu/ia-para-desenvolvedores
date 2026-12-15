# Capítulo 23 — Segurança, privacidade e governança

**Laboratório 23:** atacar o próprio assistente de atendimento em
ambiente controlado e implementar as defesas. Sete ataques
(injeção direta e indireta, documento envenenado, imagem que vaza
dados, ferramenta de terceiro trocada, permissão demais e segredo
no log) rodam sem defesas e com defesas, e cada um vira um teste.

```bash
uv sync
uv run pytest -q
uv run python -m cap23.atacar --detalhes
uv run python -m cap23.atacar --matriz    # que defesa barra o quê
uv run python -m cap23.detector           # limites do detector
docker pull python:3.14-slim
uv run python -m cap23.isolado            # código num contêiner sem rede
```

O "modelo" é um roteiro escrito à mão que obedece a toda
instrução que aparece no contexto: o pior caso. As defesas ficam
no código e não dependem de o modelo resistir. Todos os dados são
fictícios, e nenhum e-mail sai de verdade: o laboratório registra
o que teria saído.

- `src/cap23/app.py`: o assistente, suas ferramentas e onde cada
  defesa entra.
- `src/cap23/defesas.py`: redação de segredos, aprovação,
  validação e higiene da saída, impressão digital de ferramenta.
- `src/cap23/roteiros.py`: os ataques e o critério de sucesso de
  cada um.
- `src/cap23/detector.py`: detector de injeção por padrões, com
  acertos e erros medidos em `dados/textos-rotulados.yaml`.
- `src/cap23/isolado.py`: rodar código gerado num contêiner sem
  rede, sem escrita e sem segredos.
