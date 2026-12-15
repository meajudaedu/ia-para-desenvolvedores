# Laboratório 19: servidor MCP do ERP

Servidor MCP (SDK oficial `mcp` 2.3.0, revisão 2026-07-28 do
protocolo) que expõe as ferramentas do capítulo 11. Cada
requisição traz um token; o token diz quem é o usuário do ERP e
quais escopos o cliente recebeu:

| Escopo | O que libera |
|---|---|
| `erp:ler` | `buscar_clientes`, `consultar_produto`, `consultar_estoque`, `listar_pedidos` e o recurso `aurora://pedidos/{numero}` |
| `pedidos:solicitar` | `solicitar_pedido` (registra para aprovação; não cria pedido) |

```bash
cd capitulos/cap19-mcp
uv sync
uv run pytest -q
LEITURA=$(uv run python -m cap19.emitir marina erp:ler)
COMPLETO=$(uv run python -m cap19.emitir marina erp:ler \
  pedidos:solicitar --cliente assistente-comercial)
uv run python -m cap19.servir &      # http://127.0.0.1:8019/mcp
AURORA_MCP_TOKEN=$LEITURA uv run python -m cap19.cliente ferramentas
AURORA_MCP_TOKEN=$LEITURA uv run python -m cap19.cliente \
  chamar listar_pedidos '{"cliente_id": 7}'
AURORA_MCP_TOKEN=$COMPLETO uv run python -m cap19.assistente
uv run python -m cap11.aprovar 1 --por helena
```

O "servidor de autorização" do laboratório é o arquivo
`tokens.json`, que guarda só o hash de cada token. Em produção,
os tokens vêm de um servidor OAuth e `credenciais.py` passa a
conferir a assinatura e o público (`aud`) do token.

O assistente (`cap19.assistente`) usa passos escritos à mão
(`roteiros.py`), que imitam os pedidos de ferramenta de um
modelo; não são saídas de modelo. As ferramentas, os escopos e as
recusas são reais.

Para ligar num host (Claude Desktop, VS Code, Cursor), aponte o
host para `http://127.0.0.1:8019/mcp` com o cabeçalho
`Authorization: Bearer <token>`; o formato da configuração muda de
host para host.
