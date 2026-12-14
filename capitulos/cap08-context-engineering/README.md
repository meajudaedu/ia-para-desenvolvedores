# Capítulo 8 — Context Engineering

**Laboratório 8:** assistente que monta o contexto com as regras,
a documentação e os padrões da Aurora, dentro de um orçamento de
tokens.

```bash
uv sync --all-extras
uv run pytest -q                       # sem chave de API
uv run python -m cap08.montar "Como fica a comissão de um representante que vendeu R$ 130.000,00 com meta de R$ 100.000,00, se o cliente pagou com 40 dias de atraso?"
uv run python -m cap08.montar "..." --janela 1100   # orçamento curto
uv run python -m cap08.montar "..." --mostrar       # texto final
```

Com um modelo de verdade (gasta tokens; o `--janela` passa a ser a
janela real do modelo):

```bash
AURORA_PROVEDOR=anthropic uv run python -m cap08.montar "..." \
    --janela 200000 --saida 2000 --perguntar <modelo>
```

- `src/cap08/montador.py`: orçamento = janela × (1 − margem) − saída;
  obrigatório (instruções, regras, pergunta) ou cabe ou é erro;
  o resto entra por prioridade; pergunta no fim.
- `src/cap08/documentos.py`: trechos por seção `##` de
  `aurora/documentos` e busca BM25 com corte de relevância.
- `src/cap08/historico.py`: turnos recentes inteiros, antigos
  resumidos (extrativo ou com modelo).
- `src/cap08/contagem.py`: contador aproximado e contadores dos
  provedores (`messages.count_tokens` e `responses.input_tokens`).
- `dados/conversa.yaml`: a conversa de exemplo do capítulo.
