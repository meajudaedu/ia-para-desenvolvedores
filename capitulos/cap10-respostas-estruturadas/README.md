# Capítulo 10 — Respostas estruturadas e integração com sistemas

**Laboratório 10:** pedidos de compra que chegam por e-mail viram
JSON validado para o ERP. O esquema garante o formato; o código
garante as regras de negócio; o que não fecha vai para revisão.

```bash
uv sync --all-extras
uv run pytest -q
uv run python -m cap10.extrair dados/emails
uv run python -m cap10.extrair dados/emails --mostrar 04
```

Sem `AURORA_PROVEDOR` (ou com `simulado`), o extrator usa as
respostas de `prompts/extrair-pedido/gravacoes/v1.yaml`. Elas foram
escritas à mão para testar o arnês e não são saída de modelo. Com
um modelo real (gasta tokens):

```bash
AURORA_PROVEDOR=openai AURORA_MODELO=<modelo> \
  uv run python -m cap10.extrair dados/emails
```

- `src/cap10/modelos.py`: `PedidoExtraido` (o que o modelo
  devolve) e `PedidoParaErp` (o que o ERP recebe).
- `src/cap10/extrator.py`: chamada com esquema estrito, uma
  correção quando o JSON não valida e a política de destinos.
- `src/cap10/validacao.py`: SKU, unidade e dúvidas.
- `src/cap10/fila.py`: fila de revisão em SQLite.
- `dados/emails/`: os sete e-mails do capítulo.
