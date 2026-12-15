"""O núcleo da plataforma: a porta de entrada dos três serviços.

A ordem importa. Primeiro o plano (o serviço está contratado?),
depois o ritmo (limite por minuto da empresa, um balde para todos
os serviços), depois o dinheiro (orçamento do mês decide o modelo
ou recusa), depois a resposta, a conferência da saída e o
registro do consumo. Cada empresa tem o seu balde, o seu
orçamento, os seus índices e os seus contatos oficiais; os dados
de todas ficam no mesmo PostgreSQL, separados por política de
linha.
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

from .atendimento import Atendimento
from .banco import Banco
from .consumo import Consumo
from .erp import AssistenteErp
from .erros import Recusada
from .inquilinos import Inquilino, carregar
from .respostas import criar_assistente

__all__ = ["Plataforma", "Recusada", "Resultado"]


@dataclass
class Resultado:
    texto: str
    situacao: str
    fontes: list[str]
    modelo: str
    custo_usd: Decimal
    problemas: list[str]


class Plataforma:
    def __init__(self, pasta: Path, banco: Banco,
                 versao_prompt: int = 1,
                 versao: str = "desenvolvimento",
                 relogio=time.time,
                 inquilinos: dict[str, Inquilino] | None = None,
                 assistentes: dict | None = None) -> None:
        self.inquilinos = inquilinos or carregar()
        self.versao, self.relogio = versao, relogio
        self.versao_prompt, self.banco = versao_prompt, banco
        self.assistentes = assistentes or {
            id_: criar_assistente(inq, versao_prompt)
            for id_, inq in self.inquilinos.items()
            if "rh" in inq.plano.servicos}
        pasta.mkdir(parents=True, exist_ok=True)
        self.consumo = Consumo(banco, carregar_precos())
        self.atendimento = Atendimento(self, pasta)
        self.erp = AssistenteErp(pasta)
        self.limites = {id_: controles.LimiteDeTaxa(
            inq.plano.por_minuto)
            for id_, inq in self.inquilinos.items()}
        # O assistente de cada empresa guarda o modelo e a última
        # medição: uma pergunta por vez por empresa.
        self.travas = {id_: threading.Lock()
                       for id_ in self.inquilinos}

    def agora(self) -> datetime:
        return datetime.fromtimestamp(self.relogio(), UTC)

    def entrar(self, empresa: str, servico: str) -> Inquilino:
        """Plano e ritmo, nessa ordem, para qualquer serviço."""
        inq = self.inquilinos[empresa]
        if servico not in inq.plano.servicos:
            raise Recusada(403, f"o plano da {inq.nome} não "
                                f"inclui o serviço {servico}")
        if not self.limites[inq.id].permitir(inq.id,
                                             self.relogio()):
            raise Recusada(429, "muitas chamadas por minuto")
        return inq

    def situacao_do_orcamento(self, inq: Inquilino) -> str:
        if not inq.na_nuvem:
            return "local"
        gasto = self.consumo.gasto(inq.id, self.agora()
                                   .strftime("%Y-%m"))
        return controles.Orcamento(inq.plano.orcamento_usd
                                   ).situacao(gasto)

    def modelo_do_mes(self, inq: Inquilino) -> str:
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
        inq = self.entrar(ctx.empresa, "rh")
        with self.travas[inq.id]:
            modelo = self.modelo_do_mes(inq)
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
            self.agora(), inq.id, "rh", ctx.usuario, situacao,
            modelo if u else "-", entrada, saida, self.versao)
        fontes = r.fontes if situacao == "respondida" else []
        return Resultado(redigir(texto), situacao, fontes, modelo,
                         custo, problemas)

    def receber_chamado(self, ctx: Contexto, referencia: str,
                        cliente: str, texto: str
                        ) -> tuple[int, bool]:
        self.entrar(ctx.empresa, "atendimento")
        return self.atendimento.receber(ctx.empresa, referencia,
                                        cliente, texto)

    def conversar_erp(self, ctx: Contexto, pedido: str,
                      confirmar: bool) -> dict:
        inq = self.entrar(ctx.empresa, "erp")
        modelo = self.modelo_do_mes(inq)
        r = self.erp.conversar(ctx.usuario, pedido, confirmar)
        entrada, saida = r.pop("tokens")
        self.consumo.registrar(
            self.agora(), inq.id, "erp", ctx.usuario,
            r["situacao"], modelo if entrada else "-", entrada,
            saida, self.versao)
        return r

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
            d = por_empresa.get(id_, {"chamadas": 0,
                                      "atendidas": 0,
                                      "custo_usd": Decimal(0)})
            custo_brl = (d["custo_usd"] * cotacao
                         + dedicados.get(id_, Decimal(0)))
            saida.append({
                "empresa": id_, "chamadas": d["chamadas"],
                "atendidas": d["atendidas"],
                "custo_modelo_usd": round(d["custo_usd"], 4),
                "custo_brl": round(custo_brl, 2),
                "mensalidade_brl": inq.plano.mensal_brl,
                "margem_brl": round(inq.plano.mensal_brl
                                    - custo_brl, 2),
                "orcamento": self.situacao_do_orcamento(inq)})
        return saida
