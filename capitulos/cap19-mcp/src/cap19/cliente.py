"""Cliente de teste do servidor MCP do ERP.

  python -m cap19.cliente ferramentas
  python -m cap19.cliente chamar buscar_clientes '{"termo": "Ho"}'
  python -m cap19.cliente ler aurora://pedidos/101

O token vem de AURORA_MCP_TOKEN. É o mesmo caminho que um
assistente (Claude Desktop, um IDE, o agente do capítulo 17)
percorre: descobrir, listar e chamar.
"""
import argparse
import asyncio
import json
import os
import textwrap

import httpx2
from mcp import Client, MCPError
from mcp.client.streamable_http import streamable_http_client

from .servidor import URL


DESAFIOS: list[str] = []   # recusas do servidor, para mostrar


async def _guardar(r: httpx2.Response) -> None:
    if r.status_code in (401, 403):
        DESAFIOS.append(f"HTTP {r.status_code} "
                        f"{r.headers.get('www-authenticate')}")


def conectar(token: str | None, url: str = f"{URL}/mcp",
             http: httpx2.AsyncClient | None = None,
             **opcoes) -> Client:
    http = http or httpx2.AsyncClient(timeout=30)
    if token:
        http.headers["Authorization"] = f"Bearer {token}"
    http.event_hooks["response"].append(_guardar)
    return Client(streamable_http_client(url, http_client=http),
                  **opcoes)


def mostrar(*partes) -> None:
    print(textwrap.fill(" ".join(map(str, partes)), 66,
                        subsequent_indent="  "))


def texto(resultado) -> str:
    partes = [c.text for c in resultado.content
              if getattr(c, "text", None)]
    marca = "ERRO: " if getattr(resultado, "is_error", 0) else ""
    return marca + "\n".join(partes)


async def rodar(a: argparse.Namespace) -> None:
    async with conectar(os.environ.get("AURORA_MCP_TOKEN")) as c:
        print(f"servidor: {c.server_info.name} "
              f"{c.server_info.version}; protocolo "
              f"{c.protocol_version}")
        if a.acao == "ferramentas":
            for t in (await c.list_tools()).tools:
                anot = t.annotations
                le = anot and anot.read_only_hint
                print(f"- {t.name}{'' if le else ' (grava)'}")
        elif a.acao == "chamar":
            args = json.loads(a.argumentos or "{}")
            mostrar(texto(await c.call_tool(a.alvo, args)))
        elif a.acao == "ler":
            r = await c.read_resource(a.alvo)
            mostrar(r.contents[0].text)


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("acao",
                   choices=["ferramentas", "chamar", "ler"])
    p.add_argument("alvo", nargs="?")
    p.add_argument("argumentos", nargs="?")
    try:
        asyncio.run(rodar(p.parse_args()))
    except Exception as e:
        while isinstance(e, ExceptionGroup):
            e = e.exceptions[0]
        mostrar("recusado:", DESAFIOS[-1] if DESAFIOS else e)


if __name__ == "__main__":
    principal()
