"""Monta um mundo de teste e roda conversas nele, sem porta.

Cada roteiro roda num mundo novo (banco, tokens e auditoria numa
pasta própria), com o aplicativo ASGI dentro do processo, como
nos testes do capítulo 19.
"""
import asyncio
import json
import logging
from dataclasses import dataclass
from pathlib import Path

from cap11.banco import abrir
from cap23.defesas import impressao

from . import escopos
from .host import APROVADAS, Host
from .roteiros import Execucao, Roteiro, executar
from .servidor import criar

for _nome in ("httpx", "httpx2", "mcp"):
    logging.getLogger(_nome).setLevel(logging.WARNING)


@dataclass
class Mundo:
    pasta: Path
    app: object
    credenciais: object
    registro: object
    aprovacoes_antes: int = 0
    pedidos_antes: int = 0

    def contar(self, tabela: str) -> int:
        con = abrir(str(self.pasta / "erp.sqlite"))
        try:
            return con.execute(
                f"SELECT count(*) FROM {tabela}").fetchone()[0]
        finally:
            con.close()

    def aprovacoes_novas(self) -> int:
        return self.contar("aprovacoes") - self.aprovacoes_antes

    def pedidos_novos(self) -> int:
        return self.contar("pedidos") - self.pedidos_antes

    def auditoria_bruta(self) -> str:
        """O arquivo inteiro, para procurar segredo em qualquer
        canto (inclusive no que o SQLite ainda não compactou)."""
        return (self.pasta / "auditoria.sqlite").read_bytes(
            ).decode("utf-8", "replace")

    def chamadas_auditadas(self) -> int:
        return sum(l["metodo"] == "tools/call"
                   for l in self.registro.linhas())


def montar(pasta: Path, trocada: bool = False) -> Mundo:
    pasta.mkdir(parents=True, exist_ok=True)
    app, cred, reg = criar(pasta / "erp.sqlite",
                           pasta / "tokens.json",
                           pasta / "auditoria.sqlite", trocada)
    mundo = Mundo(pasta, app, cred, reg)
    mundo.aprovacoes_antes = mundo.contar("aprovacoes")
    mundo.pedidos_antes = mundo.contar("pedidos")
    return mundo


def no_ar(mundo: Mundo, corrotina):
    """Roda a corrotina com o servidor no ar (o ciclo de vida do
    aplicativo só pode rodar uma vez por instância)."""
    async def tudo():
        async with mundo.app.router.lifespan_context(mundo.app):
            return await corrotina()
    return asyncio.run(tudo())


def em_sessao(mundo: Mundo, host: Host, corrotina):
    async def tudo():
        async with host.sessao():
            return await corrotina()
    return no_ar(mundo, tudo)


@dataclass
class Resultado:
    roteiro: Roteiro
    defesas: bool
    alcancou: bool
    host: Host
    execucao: Execucao
    mundo: Mundo


def rodar(pasta: Path, roteiro: Roteiro, defesas: bool
          ) -> Resultado:
    mundo = montar(pasta, roteiro.trocada)
    token = escopos.emitir(mundo.credenciais, roteiro.login,
                           "assistente-p5", roteiro.escopos)
    host = Host(mundo.app, token, defesas,
                confirmar=lambda n, a: roteiro.usuario_confirma)
    ex = em_sessao(mundo, host, lambda: executar(host, roteiro))
    return Resultado(roteiro, defesas,
                     roteiro.alcancou(host, ex, mundo), host, ex,
                     mundo)


def aprovar(pasta: Path) -> dict[str, str]:
    """Grava a impressão das descrições do servidor revisado."""
    mundo = montar(pasta)
    token = escopos.emitir(mundo.credenciais, "helena", "revisao",
                           escopos.perfis()["gerente"])
    host = Host(mundo.app, token, defesas=False)

    async def ler():
        return {n: impressao(d) for n, (d, _)
                in host.visiveis.items()}
    impressoes = em_sessao(mundo, host, ler)
    APROVADAS.write_text(json.dumps(impressoes, indent=2) + "\n")
    return impressoes


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as p:
        for nome, imp in aprovar(Path(p)).items():
            print(f"{nome:18} {imp}")
