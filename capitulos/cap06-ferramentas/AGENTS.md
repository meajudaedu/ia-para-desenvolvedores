# Instruções para agentes de programação

Este arquivo é lido por agentes de programação (Codex, Claude Code, Cursor, Copilot e outros
que seguem a convenção AGENTS.md). Ele vale para pessoas também.

## Projeto
Módulo de preços da Distribuidora Aurora (empresa fictícia). Python 3.14, gerenciado com uv.

## Comandos
- Instalar: `uv sync`
- Testar: `uv run pytest -q` (precisa passar antes de qualquer commit)
- Verificar a branch: `uv run python ferramentas/verificar_branch.py main`

## Regras
- Trabalhe numa branch própria, nunca na `main`.
- Escreva ou ajuste os testes antes de mudar o comportamento.
- Valores em dinheiro usam `Decimal`, nunca `float`.
- Não altere `src/aurora_precos/tabela_oficial.py`: a tabela de preços é mantida pelo comercial.
- Não adicione dependências sem pedir.
- Não grave chaves, senhas ou dados de clientes em arquivos.
- Ao terminar, mostre o diff e o resultado dos testes; não faça merge nem push.
