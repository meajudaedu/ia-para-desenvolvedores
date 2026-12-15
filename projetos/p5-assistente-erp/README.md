# Projeto 5: assistente integrado ao ERP por MCP

O servidor MCP do capítulo 19 com um escopo financeiro, auditoria
de toda chamada (aceita ou recusada) e um host que conversa com
ele. Os ataques do capítulo 23 rodam com um "modelo" obediente,
sem chave de API e sem rede.

    uv run pytest -q               # 24 testes
    uv run python -m p5.avaliar    # perfis, ataques e auditoria
    uv run python -m p5.custo      # custo por conversa e por mês
    uv run python -m p5.cenario    # regrava as impressões aprovadas
    uv run python -m p5.servir     # servidor em 127.0.0.1:8019/mcp
    uv run python -m p5.servir --emitir marina erp:ler

| Módulo | O que faz |
|---|---|
| escopos | financeiro:ler e a regra de emissão por papel |
| auditoria | registro nas camadas MCP e HTTP, com redação |
| servidor | o servidor do cap19 + consultar_titulos + auditoria |
| host | o lado do aplicativo: fixar, confirmar, delimitar, renderizar |
| roteiros | os 7 ataques e as 3 conversas legítimas |
| perfis | a matriz contra dados/perfis-esperados.yaml |

Os produtos de dados/fornecedor.sql são fictícios e só existem no
banco de teste, para os ataques de injeção indireta.
