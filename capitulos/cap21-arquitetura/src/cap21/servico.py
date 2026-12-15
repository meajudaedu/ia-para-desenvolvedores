"""O serviço de pedidos por e-mail, para várias empresas.

As regras de negócio são as do capítulo 10, sem mudar uma
linha: cap10.extrator.processar recebe um "provedor" e um nome
lógico de modelo. Quem é esse provedor, este módulo decide.
"""
import sqlite3
from dataclasses import dataclass

from aurora_ia import ErroTransitorio
from cap10.extrator import Resultado, processar

from .empresas import Auditoria, Contexto, Empresa
from .pilha import Fabrica, Pilha


@dataclass
class Instalacao:
    """O que cada empresa tem de seu."""

    empresa: Empresa
    pilha: Pilha
    erp: sqlite3.Connection
    remetentes: dict[str, int]


class ServicoDePedidos:
    def __init__(self, instalacoes: dict[str, Instalacao],
                 auditoria: Auditoria) -> None:
        self.instalacoes, self.auditoria = instalacoes, auditoria

    def processar(self, ctx: Contexto, bruto: str) -> Resultado:
        inst = self.instalacoes[ctx.empresa]
        inst.pilha.ultimas.clear()
        try:
            res = processar(bruto, inst.pilha, "extracao",
                            inst.erp, inst.remetentes)
        except ErroTransitorio as e:
            # Sem provedor agora: o e-mail espera, não se perde.
            res = Resultado("aguardando", [str(e)])
        for origem, r in inst.pilha.ultimas or [("-", None)]:
            self.auditoria.registrar(
                ctx, "extrair-pedido", origem or "-",
                r.modelo if r else "-",
                r.tokens_entrada if r else 0,
                r.tokens_saida if r else 0, bruto, res.destino)
        return res


def montar(empresas: dict[str, Empresa], fabrica: Fabrica,
           erps: dict[str, sqlite3.Connection],
           remetentes: dict[str, dict[str, int]],
           relogio=None) -> ServicoDePedidos:
    extra = {"relogio": relogio} if relogio else {}
    inst = {id_: Instalacao(e, Pilha(e, fabrica, **extra),
                            erps[id_], remetentes[id_])
            for id_, e in empresas.items()}
    return ServicoDePedidos(inst, Auditoria())
