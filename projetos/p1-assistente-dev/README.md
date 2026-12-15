# Projeto 1: Assistente de revisão de branches

Revisa uma branch antes da revisão humana, em três camadas:

1. **Regras determinísticas** (`src/p1/regras.py`): segredo no
   código, arquivo protegido, branch grande demais, teste que já
   existia alterado por agente, testes que falham, código sem
   teste. São a única camada que bloqueia.
2. **Revisão com modelo** (`src/p1/revisor.py`, prompt
   `revisar-branch` v1): comentários ancorados nas linhas novas do
   diff; o que cai fora delas é descartado. Vira ponto de atenção.
3. **Testes sugeridos** (`src/p1/testes.py`, prompt `gerar-testes`
   v1): o modelo escreve testes para as regras da descrição e o
   assistente roda numa cópia do repositório. Falha é ponto de
   atenção, nunca bloqueio, e o teste não entra na branch.

O assistente nunca aprova: a branch sai "bloqueada" ou "pronta
para revisão humana".

## Rodar

```bash
uv sync
uv run pytest -q                       # 28 testes
uv run python -m p1.revisar --cenario 2-taxa-anapolis
uv run python -m p1.avaliar            # cobertura e precisão
uv run python -m p1.custo              # custo por mês
```

Ou, da raiz do repositório: `make proj-1`.

Os cinco cenários de `dados/branches/` viram repositórios Git em
`trabalho/` (o aurora-frete de `dados/alvo/` na main e uma branch
por cenário). As datas são fixas, então os hashes saem iguais.

## Sem chave de API

Com `AURORA_PROVEDOR` vazio ou `simulado`, as respostas do modelo
vêm de `dados/gravacoes.yaml`. Elas foram **escritas à mão** para
exercitar o projeto; não são saída de modelo. Com um provedor
real:

```bash
export AURORA_PROVEDOR=anthropic AURORA_MODELO=claude-sonnet-5-5
uv run python -m p1.revisar --cenario 1-historico --gravar
```

`--gravar` acrescenta as respostas reais ao arquivo, e então
`p1.avaliar` passa a medir o modelo, não o encanamento.

## Num repositório seu

Copie `dados/alvo/revisor.toml` para a raiz do repositório e
ajuste as pastas. No CI:

```bash
uv run --project caminho/do/p1 python -m p1.revisar --repo . \
    --descricao-arquivo descricao-do-pr.md --markdown > comentario.md
```

O código de saída é 1 quando a branch fica bloqueada. Rode os
testes sugeridos dentro de um contêiner sem rede (capítulo 23).

Preços: `capitulos/cap24-custos/dados/precos.toml`, consultados em
15/12/2026; confira antes de usar.
