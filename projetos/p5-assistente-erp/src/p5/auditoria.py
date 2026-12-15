"""A auditoria do servidor: toda chamada, aceita ou recusada.

Duas portas, porque a recusa pode acontecer em dois lugares. O
middleware do MCP vê cada tools/call e resources/read que chega
ao servidor, com o usuário do token e o resultado. O middleware
HTTP, por fora de tudo, vê o que o MCP nem chega a ver: o 401 de
quem veio sem token válido e o 403 do porteiro por falta de
escopo. Nenhuma das duas grava o token; os argumentos passam pela
redação de segredos do capítulo 23.
"""
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from cap23 import defesas
from mcp.server.auth.middleware.auth_context import (
    get_access_token)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY,
    instante REAL NOT NULL,
    camada TEXT NOT NULL,        -- mcp ou http
    login TEXT,
    cliente_mcp TEXT,
    metodo TEXT NOT NULL,
    alvo TEXT,                   -- ferramenta ou recurso
    argumentos TEXT,
    decisao TEXT NOT NULL,       -- ok, erro, 401 ou 403
    detalhe TEXT
);
"""
AUDITADOS = {"tools/call", "resources/read"}
TOKEN = re.compile(r"aur_[A-Za-z0-9_-]{16,}")   # tokens do cap19


def redigir(texto: str) -> str:
    """Segredos do cap23 e tokens de acesso viram marcação."""
    return TOKEN.sub("[token removido]", defesas.redigir(texto))


class Registro:
    def __init__(self, arquivo: Path, relogio=time.time) -> None:
        self.arquivo, self.relogio = arquivo, relogio
        with closing(self._abrir()) as con, con:
            con.executescript(ESQUEMA)

    def _abrir(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.arquivo)
        con.row_factory = sqlite3.Row
        return con

    def gravar(self, camada, login, cliente, metodo, alvo,
               argumentos, decisao, detalhe="") -> None:
        args = redigir(json.dumps(argumentos, ensure_ascii=False,
                                  default=str))
        with closing(self._abrir()) as con, con:
            con.execute(
                "INSERT INTO auditoria (instante, camada, login,"
                " cliente_mcp, metodo, alvo, argumentos, decisao,"
                " detalhe) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (self.relogio(), camada, login, cliente, metodo,
                 alvo, args, decisao, redigir(detalhe)[:300]))

    def linhas(self) -> list[sqlite3.Row]:
        with closing(self._abrir()) as con:
            return con.execute("SELECT * FROM auditoria"
                               " ORDER BY id").fetchall()


class AuditoriaMCP:
    """Middleware do MCP: depois do porteiro, antes da ferramenta."""

    def __init__(self, registro: Registro) -> None:
        self.registro = registro

    async def __call__(self, ctx, call_next):
        if ctx.method not in AUDITADOS:
            return await call_next(ctx)
        token = get_access_token()
        params = dict(ctx.params or {})
        alvo = params.get("name") or params.get("uri")
        args = params.get("arguments", {})
        quem = (token.subject, token.client_id) if token else (
            None, None)
        try:
            resultado = await call_next(ctx)
        except Exception as e:
            self.registro.gravar("mcp", *quem, ctx.method, alvo,
                                 args, "erro", str(e))
            raise
        erro = bool(resultado.get("isError"))
        detalhe = ""
        if erro:
            detalhe = " ".join(c.get("text", "") for c in
                               resultado.get("content", []))
        self.registro.gravar("mcp", *quem, ctx.method, alvo, args,
                             "erro" if erro else "ok", detalhe)
        return resultado


class AuditoriaHTTP:
    """Middleware ASGI, o mais externo: registra 401 e 403."""

    def __init__(self, app, registro: Registro) -> None:
        self.app, self.registro = app, registro

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        cab = dict(scope.get("headers", []))
        status = {}

        async def espiar(mensagem):
            if mensagem["type"] == "http.response.start":
                status["codigo"] = mensagem["status"]
                status["desafio"] = dict(mensagem.get(
                    "headers", [])).get(b"www-authenticate", b"")
            await send(mensagem)
        await self.app(scope, receive, espiar)
        if status.get("codigo") not in (401, 403):
            return
        user = scope.get("user")
        login = getattr(getattr(user, "access_token", None),
                        "subject", None)
        cliente = getattr(getattr(user, "access_token", None),
                          "client_id", None)
        self.registro.gravar(
            "http", login, cliente,
            cab.get(b"mcp-method", b"?").decode(),
            cab.get(b"mcp-name", b"").decode() or None, {},
            str(status["codigo"]),
            status["desafio"].decode()[:200])
