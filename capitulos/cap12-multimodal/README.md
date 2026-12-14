# Capítulo 12 — Inteligência artificial multimodal

**Laboratório 12:** triagem de notas fiscais, boletos e
comprovantes. O modelo lê a imagem ou o PDF com saída
estruturada; o código confere dígitos verificadores, CNPJ
(inclusive o alfanumérico), valores e destinatário, e decide:
lançar, conciliar, revisar ou encaminhar.

```bash
uv sync --all-extras
uv run pytest -q
uv run python -m cap12.triar dados/documentos --hoje 2026-12-14
uv run python -m cap12.triar dados/documentos --mostrar 04
```

Sem `AURORA_PROVEDOR` (ou com `simulado`), as leituras vêm de
`prompts/triar-documento/gravacoes/v1.yaml`. Elas foram escritas à
mão, imitando o que um modelo multimodal devolveria, e não são
saída de modelo. Com um modelo real que aceite imagem e PDF:

```bash
AURORA_PROVEDOR=anthropic AURORA_MODELO=<modelo> \
  uv run python -m cap12.triar dados/documentos
```

O caminho convencional, com OCR de verdade (Tesseract):

```bash
sudo apt install tesseract-ocr tesseract-ocr-por poppler-utils
uv run python -m cap12.ocr dados/documentos 2026-12-14
```

- `src/cap12/validadores.py`: CNPJ, chave de acesso da NF-e e
  linha digitável do boleto, com o fator de vencimento de 2025.
- `src/cap12/conferencia.py`: o destino de cada documento lido.
- `src/cap12/triagem.py`: arquivo, anexo, esquema e conferência.
- `src/cap12/ocr.py`: OCR e expressões regulares, mesma conferência.
- `src/cap12/documentos.py`: gera os documentos fictícios
  (`dados/documentos/`), com o Pillow do grupo dev.
