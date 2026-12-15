# Capítulo 13 — Embeddings e bancos de dados vetoriais

**Laboratório 13:** busca semântica na documentação técnica da
Aurora (`aurora/documentos/` e `aurora/documentos/tecnica/`) com
PostgreSQL e pgvector. Compara busca por palavras, por vetor,
híbrida (RRF) e híbrida com reranking, num conjunto de 42
perguntas com a resposta marcada.

```bash
make up                       # na raiz: PostgreSQL com pgvector
uv sync --all-extras
uv run pytest -q              # sem banco, o teste do PostgreSQL pula
export DATABASE_URL=postgresql://aurora:troque-esta-senha@127.0.0.1:5432/aurora
export AURORA_EMBEDDINGS=local   # modelo baixado do Hugging Face
uv run python -m cap13.indexar --recriar
uv run python -m cap13.buscar "Posso fazer deploy na sexta?" --metodo vetor
uv run python -m cap13.avaliar --erros
AURORA_RERANKER_MODELO=BAAI/bge-reranker-v2-m3 uv run python -m cap13.avaliar
uv run python -m cap13.hnsw   # recall e tempo do HNSW em 50 mil vetores
```

Sem `AURORA_EMBEDDINGS`, o laboratório usa o embedder simulado
(hash de palavras), que só serve para os testes. Os modelos
locais padrão são `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
(embeddings, 384 dimensões) e `BAAI/bge-reranker-v2-m3`
(reranker). Também funcionam `AURORA_EMBEDDINGS=ollama`
(com `AURORA_EMBEDDINGS_MODELO` e `AURORA_EMBEDDINGS_DIMENSOES`) e
`AURORA_EMBEDDINGS=openai` (com `OPENAI_API_KEY`).

- `src/cap13/trechos.py`: um trecho por seção `##`, com hash.
- `src/cap13/embeddings.py`: embedders local, Ollama, OpenAI e simulado.
- `src/cap13/indice.py`: índice em memória e no PostgreSQL
  (HNSW + busca textual), atualizado só no que mudou.
- `src/cap13/fusao.py`: Reciprocal Rank Fusion.
- `src/cap13/busca.py`: as quatro buscas e o reranker.
- `src/cap13/avaliacao.py`: acerto@1, acerto@5 e MRR.
- `dados/perguntas.yaml`: as 42 perguntas (32 paráfrases, 10 literais).
