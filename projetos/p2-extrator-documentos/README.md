# Projeto 2: Extrator inteligente de documentos

Notas fiscais, boletos e comprovantes chegam como imagem ou PDF.
O extrator lê cada um com um modelo multimodal (triagem do
capítulo 12), confere o que voltou e decide:

- **lançar** ou **conciliar**, sem ninguém tocar, quando tudo
  confere;
- **revisar**, na tela de revisão, quando alguma conferência
  falha (dígito verificador, valor contra o código de barras,
  destinatário, fornecedor cadastrado, documento repetido);
- **encaminhar** o que não é documento financeiro.

O que está pronto sai em JSON (`/api/documentos`) e por webhook
assinado com HMAC e `Idempotency-Key`.

## Rodar

```bash
uv sync
uv run pytest -q                         # 22 testes
uv run python -m p2.processar            # os 30 documentos
uv run python -m p2.avaliar              # acerto por campo
uv run python -m p2.custo                # custo por mês
P2_BANCO=trabalho/p2.sqlite \
  uv run uvicorn --factory p2.revisao:do_ambiente --port 8020
```

Ou, da raiz do repositório: `make proj-2`.

## Conjunto de teste

`dados/documentos/` tem 30 documentos fictícios e
`dados/conjunto.yaml`, o gabarito: o que está impresso em cada um
e o destino certo. `p2.documentos` refaz os dois.

## Sem chave de API

As leituras de `dados/leituras.yaml` foram **escritas à mão** a
partir do gabarito, com erros plantados; não são saída de modelo.
Com um provedor real:

```bash
export AURORA_PROVEDOR=anthropic AURORA_MODELO=claude-sonnet-5-5
uv run python -m p2.processar --banco trabalho/real.sqlite --gravar
uv run python -m p2.avaliar
```

## Webhook

```bash
export P2_SEGREDO_WEBHOOK=...    # combinado com o sistema externo
uv run python -m p2.processar --enviar https://erp.exemplo/documentos
```

Reenviar não duplica: o que já foi aceito não sai de novo, e o
receptor reconhece a `Idempotency-Key` se uma resposta se perder.

Preços: `capitulos/cap24-custos/dados/precos.toml`, consultados em
15/12/2026; confira antes de usar.
