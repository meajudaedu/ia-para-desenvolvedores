# Capítulo 5 — Modelos locais e modelos na nuvem

**Laboratório 5:** resumo das vendas da Aurora com um modelo local (Ollama), medindo velocidade e memória.

```bash
uv sync
ollama pull <modelo>
uv run python -m cap05.resumir_vendas --modelo <modelo>
uv run pytest -q    # o Ollama é simulado nos testes
```

- `src/cap05/memoria.py`: estimativa de memória por parâmetros e quantização.
- `src/cap05/ollama.py`: cliente de `/api/tags`, `/api/ps` e `/api/chat`, com tokens por segundo.
- `src/cap05/resumir_vendas.py`: a aplicação; nenhum dado sai da máquina.
