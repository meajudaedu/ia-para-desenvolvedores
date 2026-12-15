# Capítulo 14 — RAG: Retrieval-Augmented Generation

**Laboratório 14:** assistente do manual do colaborador
(`aurora/documentos/manual/`). Responde só com o que está no
manual, cita a fonte com a data de revisão e diz "não encontrei"
quando a base não cobre a pergunta. Colaborador não recebe trecho
do guia do gestor.

```bash
make up
uv sync --all-extras
uv run pytest -q
export DATABASE_URL=postgresql://aurora:troque-esta-senha@127.0.0.1:5432/aurora
export AURORA_EMBEDDINGS=local
export AURORA_RERANKER_MODELO=BAAI/bge-reranker-v2-m3
uv run python -m cap14.indexar --recriar
uv run python -m cap14.perguntar "Posso dividir minhas férias em três partes?" --fontes
uv run python -m cap14.perguntar "Qual o teto de reajuste por mérito que posso dar para alguém da minha equipe?" --perfil gestor
uv run python -m cap14.avaliar --detalhes
uv run python -m cap14.avaliar --fatiamento tamanho
```

Sem `AURORA_PROVEDOR` (ou com `simulado`), o texto das respostas
vem de `prompts/responder-com-fontes/gravacoes/v1.yaml`, escrito à
mão a partir das fontes recuperadas: não é saída de modelo. A
recuperação, o filtro de público, o limiar e a conferência das
citações rodam de verdade. Com um modelo real:

```bash
AURORA_PROVEDOR=ollama AURORA_MODELO=<modelo> \
  uv run python -m cap14.perguntar "..."
```

- `src/cap14/ingestao.py`: leitores de Markdown e HTML,
  fatiamento por seção ou por tamanho.
- `src/cap14/base.py`: base em memória e no PostgreSQL, com
  filtro de público dentro da consulta.
- `src/cap14/recuperacao.py`: busca híbrida e reranking por perfil.
- `src/cap14/assistente.py`: limiar, prompt, citações conferidas.
- `src/cap14/avaliar.py`: fonte recuperada e escolha do limiar.
- `dados/perguntas.yaml`: 28 perguntas (20 respondíveis, 6 fora
  do manual, 2 restritas ao gestor).
