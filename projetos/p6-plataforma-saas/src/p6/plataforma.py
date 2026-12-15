"""O núcleo da plataforma: uma pergunta, de ponta a ponta.

A ordem importa. Primeiro o ritmo (limite por minuto da empresa),
depois o dinheiro (orçamento do mês decide o modelo ou recusa),
depois a resposta, depois a conferência da saída e, por fim, o
registro do consumo. Cada empresa tem o seu balde, o seu
orçamento, o seu índice e os seus contatos oficiais.
"""
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from cap21.empresas import Contexto
from cap23.defesas import problemas_da_resposta, redigir
from cap24 import controles
from cap24.precos import carregar as carregar_precos
from cap24.viabilidade import carregar_negocio

from .consumo import Consumo
from .inquilinos import Inquilino, carregar
from .respostas import criar_assistente


class Recusada(Exception):
    def __init__(self, status: int, motivo: str) -> None:
        super().__init__(motivo)
        self.status, self.motivo = status, motivo


@dataclass
class Resultado:
    texto: str
    situacao: str
    fontes: list[str]
    modelo: str
    custo_usd: Decimal
    problemas: list[str]


class Plataforma:
    def __init__(self, pasta: Path, versao_prompt: int = 1,
                 versao: str = "desenvolvimento",
                 relogio=time.time,
                 inquilinos: dict[str, Inquilino] | None = None,
                 assistentes: dict | None = None) -> None:
        self.inquilinos = inquilinos or carregar()
        self.versao, self.relogio = versao, relogio
        self.versao_prompt = versao_prompt
        self.assistentes = assistentes or {
            id_: criar_assistente(inq, versao_prompt)
            for id_, inq in self.inquilinos.items()}
        pasta.mkdir(parents=True, exist_ok=True)
        self.consumo = Consumo(pasta / "consumo.sqlite",
                               carregar_precos())
        self.limites = {id_: controles.LimiteDeTaxa(
            inq.plano.por_minuto)
            for id_, inq in self.inquilinos.items()}
        # O assistente de cada empresa guarda o modelo e a última
        # medição: uma pergunta por vez por empresa.
        self.travas = {id_: threading.Lock()
                       for id_ in self.inquilinos}

    def _agora(self) -> datetime:
        return datetime.fromtimestamp(self.relogio(), UTC)

    def situacao_do_orcamento(self, inq: Inquilino) -> str:
        if not inq.na_nuvem:
            return "local"
        gasto = self.consumo.gasto(inq.id, self._agora()
                                   .strftime("%Y-%m"))
        return controles.Orcamento(inq.plano.orcamento_usd
                                   ).situacao(gasto)

    def _modelo(self, inq: Inquilino) -> str:
        situacao = self.situacao_do_orcamento(inq)
        if situacao == "local":
            return inq.rota["modelos"]["resposta"]
        try:
            return controles.escolher_modelo("resposta", situacao)
        except controles.OrcamentoEsgotado:
            raise Recusada(402, "orçamento do mês esgotado; fale "
                                "com o administrador da conta")

    def _responder(self, inq: Inquilino, modelo: str,
                   pergunta: str):
        assistente = self.assistentes[inq.id]
        assistente.modelo = modelo
        assistente.provedor.ultima = None
        r = assistente.perguntar(pergunta, "colaborador")
        return r, assistente.provedor.ultima

    def perguntar(self, ctx: Contexto,
                  pergunta: str) -> Resultado:
        inq = self.inquilinos[ctx.empresa]
        if not self.limites[inq.id].permitir(inq.id,
                                             self.relogio()):
            raise Recusada(429, "muitas perguntas por minuto")
        with self.travas[inq.id]:
            modelo = self._modelo(inq)
            r, u = self._responder(inq, modelo, pergunta)
        texto, situacao, problemas = r.texto, r.situacao, []
        if situacao == "respondida":
            problemas = problemas_da_resposta(
                texto, set(inq.emails), set(inq.dominios))
            if problemas:
                situacao = "barrada_na_saida"
                texto = ("Não posso mostrar essa resposta: ela"
                         " cita contatos que não são da empresa."
                         " O caso ficou registrado no consumo.")
        else:
            texto = (f"Não encontrei isso na base da {inq.nome}. "
                     "Procure o RH da sua empresa.")
        entrada, saida = ((u.tokens_entrada, u.tokens_saida)
                          if u else (0, 0))
        custo = self.consumo.registrar(
            self._agora().isoformat(), inq.id, ctx.usuario,
            situacao, modelo if u else "-", entrada, saida,
            self.versao)
        fontes = r.fontes if situacao == "respondida" else []
        return Resultado(redigir(texto), situacao, fontes, modelo,
                         custo, problemas)

    def painel(self, mes: str) -> list[dict]:
        """Custo, receita e margem direta por empresa (cap24)."""
        neg = carregar_negocio()
        cotacao = Decimal(neg["cotacao_usd_brl"])
        dedicados = {k: Decimal(v) for k, v in
                     neg["fixos"]["dedicados"].items()}
        por_empresa = {d["empresa"]: d
                       for d in self.consumo.resumo(mes)}
        saida = []
        for id_, inq in self.inquilinos.items():
            d = por_empresa.get(id_, {"perguntas": 0,
                                      "respondidas": 0,
                                      "custo_usd": Decimal(0)})
            custo_brl = (d["custo_usd"] * cotacao
                         + dedicados.get(id_, Decimal(0)))
            saida.append({
                "empresa": id_, "perguntas": d["perguntas"],
                "respondidas": d["respondidas"],
                "custo_modelo_usd": round(d["custo_usd"], 4),
                "custo_brl": round(custo_brl, 2),
                "mensalidade_brl": inq.plano.mensal_brl,
                "margem_brl": round(inq.plano.mensal_brl
                                    - custo_brl, 2),
                "orcamento": self.situacao_do_orcamento(inq)})
        return saida
