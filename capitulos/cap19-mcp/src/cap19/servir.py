"""Sobe o servidor MCP em http://127.0.0.1:8019/mcp."""
import os

import uvicorn
from starlette.middleware import Middleware

from .porteiro import Porteiro
from .servidor import URL, criar_servidor

METADADOS = f"{URL}/.well-known/oauth-protected-resource/mcp"


def aplicacao(banco: str | None = None,
              tokens: str | None = None):
    servidor, _ = criar_servidor(
        banco or os.environ.get("AURORA_BANCO", "aurora.sqlite"),
        tokens or os.environ.get("AURORA_TOKENS", "tokens.json"))
    app = servidor.streamable_http_app()
    # depois da autenticação, que preenche scope["auth"]
    app.user_middleware.append(
        Middleware(Porteiro, metadados=METADADOS))
    return app


if __name__ == "__main__":
    uvicorn.run(aplicacao(), host="127.0.0.1", port=8019)
