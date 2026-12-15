"""Recusa no HTTP a chamada de ferramenta sem o escopo certo.

Pela especificação, faltar escopo numa operação é um 403 com
error="insufficient_scope" e o escopo que falta; o cliente pode
então pedir um token maior (step-up). O nome da ferramenta vem
no cabeçalho Mcp-Name, que o SDK confere contra o corpo. A
ferramenta confere o escopo de novo: clientes de revisões
antigas não mandam o cabeçalho.
"""
import json

from .servidor import ESCOPO_DA_FERRAMENTA


class Porteiro:
    def __init__(self, app, metadados: str) -> None:
        self.app = app
        self.metadados = metadados

    async def __call__(self, scope, receive, send) -> None:
        cab = dict(scope.get("headers", []))
        if (scope["type"] == "http"
                and cab.get(b"mcp-method") == b"tools/call"):
            nome = cab.get(b"mcp-name", b"").decode()
            escopo = ESCOPO_DA_FERRAMENTA.get(nome)
            user, auth = scope.get("user"), scope.get("auth")
            if (escopo and getattr(user, "is_authenticated", 0)
                    and escopo not in auth.scopes):
                await self._recusar(send, escopo)
                return
        await self.app(scope, receive, send)

    async def _recusar(self, send, escopo: str) -> None:
        desafio = (f'Bearer error="insufficient_scope", '
                   f'scope="{escopo}", '
                   f'resource_metadata="{self.metadados}"')
        corpo = json.dumps({"error": "insufficient_scope",
                            "scope": escopo}).encode()
        await send({"type": "http.response.start",
                    "status": 403,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"www-authenticate", desafio.encode())]})
        await send({"type": "http.response.body", "body": corpo})
