"""O assistente do capítulo 11 como host MCP.

Em vez de importar as ferramentas, o host pergunta ao servidor
quais existem, entrega a lista ao modelo e repassa cada pedido
de ferramenta ao servidor. Quem decide o que o usuário pode é o
servidor, pelo token; o host não sabe nada do ERP.

  AURORA_MCP_TOKEN=... python -m cap19.assistente
"""
import asyncio
import json
import os
import textwrap

from aurora_ia import Ferramenta, Mensagem, ResultadoDeFerramenta

from .cliente import DESAFIOS, conectar, texto
from .roteiros import PERGUNTA, provedor_de_roteiro

INSTRUCOES = (
    "Você é o assistente comercial da Distribuidora Aurora. "
    "Use as ferramentas do ERP; não invente preço nem estoque. "
    "Pedido só existe depois de aprovado por um gerente.")


async def repassar(c, chamada) -> ResultadoDeFerramenta:
    try:
        r = await c.call_tool(chamada.nome,
                              json.loads(chamada.argumentos))
        return ResultadoDeFerramenta(chamada.id, texto(r),
                                     erro=bool(r.is_error))
    except Exception:
        recusa = DESAFIOS[-1] if DESAFIOS else "erro no servidor"
        return ResultadoDeFerramenta(
            chamada.id, f"o servidor recusou: {recusa}",
            erro=True)


async def conversar(pergunta, provedor, c, max_passos=6):
    lista = (await c.list_tools()).tools
    ferramentas = [Ferramenta(t.name, t.description or "",
                              t.input_schema) for t in lista]
    print(textwrap.fill("ferramentas: " + ", ".join(
        f.nome for f in ferramentas), 66, subsequent_indent="  "))
    mensagens = [Mensagem("system", INSTRUCOES),
                 Mensagem("user", pergunta)]
    for _ in range(max_passos):
        r = provedor.gerar(mensagens, ferramentas=ferramentas)
        if not r.chamadas:
            return r.texto
        mensagens.append(r.como_mensagem())
        resultados = []
        for ch in r.chamadas:
            res = await repassar(c, ch)
            print(textwrap.shorten(
                f"-> {ch.nome}: {res.conteudo}", 66))
            resultados.append(res)
        mensagens.append(Mensagem("user", "",
                                  resultados=tuple(resultados)))
    return "Parei: passou do limite de passos."


async def principal() -> None:
    token = os.environ["AURORA_MCP_TOKEN"]
    async with conectar(token) as c:
        final = await conversar(PERGUNTA, provedor_de_roteiro(),
                                c)
    print(textwrap.fill(final, 66))


if __name__ == "__main__":
    asyncio.run(principal())
