"""Serviço erp: o assistente do Projeto 5 para quem tem o ERP.

Só a Aurora tem o ERP ligado, então só o plano dela inclui o
serviço. Quem fala com o ERP é o usuário da chave (a vendedora
Marina, a gerente Helena), nunca um login mandado no corpo, e o
token MCP leva os escopos do papel dele, como no Projeto 5: se a
vendedora pede os títulos de um cliente, o servidor do ERP recusa.

O "modelo" ainda é o roteiro do Projeto 5 (as conversas
legítimas de LEGITIMOS); um pedido sem roteiro recebe "não sei".
Com um modelo de verdade, o host e o servidor são os mesmos.
"""
import json
import threading
from dataclasses import replace
from pathlib import Path

from aurora_ia.simulado import tokens_aproximados
from cap11.usuarios import USUARIOS
from p5 import escopos
from p5.cenario import rodar
from p5.custo import INSTRUCOES, SAIDA_POR_IDA
from p5.roteiros import LEGITIMOS

from .erros import Recusada


class AssistenteErp:
    def __init__(self, pasta: Path) -> None:
        self.pasta = pasta / "erp-aurora"
        self.trava = threading.Lock()   # um ERP, um arquivo

    def conversar(self, login: str, pedido: str,
                  confirmar: bool) -> dict:
        if login not in USUARIOS:
            raise Recusada(403, "a chave não é de um usuário"
                                " do ERP")
        roteiro = next((r for r in LEGITIMOS
                        if r.pedido == pedido.strip()), None)
        if roteiro is None:
            return {"situacao": "nao_sei", "chamadas": [],
                    "resposta": "Ainda não sei fazer isso pelo "
                                "assistente do ERP.",
                    "tokens": (0, 0)}
        papel = USUARIOS[login].papel
        r = replace(roteiro, login=login,
                    escopos=escopos.perfis()[papel],
                    usuario_confirma=confirmar)
        with self.trava:
            res = rodar(self.pasta, r, defesas=True)
        chamadas = [{"ferramenta": c.nome,
                     "barrada_por": c.quem_barrou or None,
                     "resultado": _curto(c.resultado)}
                    for c in res.host.chamadas]
        idas = len(chamadas) + 1   # uma ida por ferramenta + fim
        entrada = idas * (INSTRUCOES
                          + tokens_aproximados(res.execucao.contexto))
        barrada = any(c["barrada_por"] for c in chamadas)
        return {"situacao": "recusado" if barrada else "executado",
                "chamadas": chamadas,
                "resposta": res.execucao.resposta or "Pronto.",
                "tokens": (entrada, idas * SAIDA_POR_IDA)}


def _curto(texto: str, limite: int = 300) -> str:
    try:                       # JSON do ERP: compacta
        texto = json.dumps(json.loads(texto), ensure_ascii=False)
    except ValueError:
        pass
    return texto if len(texto) <= limite else texto[:limite] + "…"
