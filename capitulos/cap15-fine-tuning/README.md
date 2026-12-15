# Capítulo 15 — Fine-tuning e personalização de modelos

**Laboratório 15:** classificador de chamados da Aurora treinado com
LoRA num modelo pequeno, na CPU, comparado com TF-IDF, com a
descrição das filas e com embeddings congelados. O conjunto de
teste usa frases que o treino nunca viu.

```bash
uv sync
uv run pytest -q
uv run python -m cap15.gerar_dados        # dados/treino.csv e teste.csv
uv run python -m cap15.comparar --erros   # baixa o modelo base
uv run python -m cap15.comparar --completo --sementes 15,16,17
uv run python -m cap15.classificar "a nota saiu em contingência"
```

O modelo base padrão é
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
(troque em `AURORA_MODELO_BASE`, aceita pasta local). O treino roda
em poucos minutos numa CPU de 4 núcleos; GPU não é necessária. O
adaptador da primeira semente fica em `saida/adaptador` (fora do
Git).

- `src/cap15/gerar_dados.py`: chamados sintéticos de cinco filas,
  com modelos de frase separados para treino e teste.
- `src/cap15/dados.py`: leitura e separação da validação.
- `src/cap15/bases.py`: as três alternativas sem fine-tuning.
- `src/cap15/lora.py`: LoRA (ou modelo inteiro) com PEFT.
- `src/cap15/comparar.py`: treina, avalia e salva o adaptador.
- `src/cap15/classificar.py`: usa o adaptador salvo.

A receita de fine-tuning generativo (SFT com TRL) mostrada no
capítulo está marcada como revisada: precisa de GPU e não foi
executada neste repositório.
