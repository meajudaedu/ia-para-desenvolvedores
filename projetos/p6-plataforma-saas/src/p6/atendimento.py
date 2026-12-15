"""Serviço de atendimento: a central do Projeto 4 para cada empresa.

O portal da empresa manda o chamado; a API grava o chamado e o
trabalho na mesma transação e responde 202. O trabalhador pega o
trabalho, gera o rascunho com a base, os contatos e o modelo da
empresa e grava. O atendente da empresa (a chave diz quem é)
aprova ou corrige, e o envio só existe com aprovação: quem cuida
disso é o gatilho do banco, não este arquivo.

A Aurora usa a base, os chamados e os rascunhos gravados do
Projeto 4; a Boreal, a base de dados/atendimento/boreal.
"""
import json
import os
from dataclasses import replace
from pathlib import Path
from string import Template

import yaml
from aurora_ia import ProvedorSimulado, criar_provedor
from cap07.biblioteca import Prompt
from cap07.biblioteca import carregar as carregar_prompt
from cap11.banco import abrir
from cap13.embeddings import criar_embedder
from cap13.montagem import criar_reranker
from cap14.base import BaseMemoria
from cap14.ingestao import carregar as carregar_docs
from cap14.ingestao import fatiar
from cap14.recuperacao import Recuperador
from p4 import montagem as p4
from p4.gravacoes import provedor_gravado
from p4.pedidos import SEM_PEDIDO, descrever
from p4.sugestao import Sugeridor, Sugestao
from p5.servidor import preparar_banco

from .erros import Recusada
from .inquilinos import DADOS, Inquilino
from .respostas import Gravado, Medidor

VERSAO_PROMPT = 2


def prompt_de_atendimento(inq: Inquilino) -> Prompt:
    p = carregar_prompt("sugerir-resposta", VERSAO_PROMPT)
    sistema = Template(p.sistema).safe_substitute(
        empresa=inq.nome)
    return replace(p, sistema=sistema,
                   variaveis=("contexto", "pedido", "chamado"))


class PorTrecho(Gravado):
    """Rascunho escrito à mão, escolhido por um trecho do chamado
    (como no Projeto 4), com [[Seção]] virando [n]."""

    def __init__(self, casos: list[dict]) -> None:
        self.casos = casos

    def escolher(self, conteudo: str) -> str:
        return next((c["resposta"] for c in self.casos
                     if c["trecho"] in conteudo), "NAO_ENCONTREI")


class Tolerante:
    """O provedor gravado do Projeto 4 avisa com KeyError quando
    o chamado não tem rascunho; aqui isso vira NAO_ENCONTREI."""

    def __init__(self, provedor) -> None:
        self.provedor = provedor

    def gerar(self, mensagens, **opcoes):
        try:
            return self.provedor.gerar(mensagens, **opcoes)
        except KeyError:
            return ProvedorSimulado(lambda _: "NAO_ENCONTREI"
                                    ).gerar(mensagens, **opcoes)


def criar_sugeridor(inq: Inquilino) -> Sugeridor:
    cfg = inq.atendimento
    simulado = os.environ.get("AURORA_PROVEDOR",
                              "simulado") == "simulado"
    if cfg["base"] == "projeto-4":
        recuperador = p4.criar_recuperador()
        provedor = Tolerante(provedor_gravado())
    else:
        embedder = criar_embedder()
        base = BaseMemoria()
        pasta = DADOS / "atendimento" / cfg["base"]
        base.atualizar(fatiar(carregar_docs(pasta), "secao"),
                       embedder)
        recuperador = Recuperador(base, embedder, criar_reranker())
        arquivo = DADOS / "atendimento" / f"{cfg['base']}.yaml"
        provedor = PorTrecho(yaml.safe_load(arquivo.read_text(
            encoding="utf-8"))["rascunhos"])
    if not simulado:                 # a rota da empresa decide
        provedor = criar_provedor(inq.rota["formato"])
    return Sugeridor(recuperador, Medidor(provedor),
                     prompt_de_atendimento(inq),
                     inq.rota["modelos"]["resposta"], p4.LIMIAR,
                     oficiais=set(cfg["emails"]),
                     dominios=set(cfg["dominios"]))


class Atendimento:
    def __init__(self, plataforma, pasta: Path) -> None:
        self.p = plataforma
        self.erp = pasta / "erp-aurora" / "erp.sqlite"
        self.sugeridores = {
            id_: criar_sugeridor(inq)
            for id_, inq in plataforma.inquilinos.items()
            if "atendimento" in inq.plano.servicos}

    def receber(self, empresa: str, referencia: str,
                cliente: str, texto: str) -> tuple[int, bool]:
        """Grava chamado e trabalho juntos. (id, novo?)"""
        with self.p.banco.da_empresa(empresa) as con:
            linha = con.execute(
                "INSERT INTO chamados (referencia, cliente,"
                " texto) VALUES (%s, %s, %s)"
                " ON CONFLICT (empresa, referencia) DO NOTHING"
                " RETURNING id", (referencia, cliente, texto)
            ).fetchone()
            if linha is None:        # o portal mandou de novo
                return con.execute(
                    "SELECT id FROM chamados"
                    " WHERE referencia = %s",
                    (referencia,)).fetchone()["id"], False
            con.execute("INSERT INTO trabalhos (tipo, chamado_id)"
                        " VALUES ('rascunhar', %s)",
                        (linha["id"],))
        return linha["id"], True

    def _pedido(self, inq: Inquilino, cliente: str,
                texto: str) -> str:
        if inq.atendimento["base"] != "projeto-4":
            return SEM_PEDIDO        # sem ERP ligado
        self.erp.parent.mkdir(parents=True, exist_ok=True)
        preparar_banco(self.erp)     # o mesmo ERP do serviço erp
        erp = abrir(str(self.erp))
        try:
            return descrever(erp, cliente, texto)
        finally:
            erp.close()

    def rascunhar(self, empresa: str, chamado_id: int) -> str:
        """Gera o rascunho, se ainda não existe."""
        inq = self.p.inquilinos[empresa]
        with self.p.banco.da_empresa(empresa) as con:
            if con.execute("SELECT 1 FROM rascunhos"
                           " WHERE chamado_id = %s",
                           (chamado_id,)).fetchone():
                return "repetido"
            c = con.execute("SELECT cliente, texto FROM chamados"
                            " WHERE id = %s",
                            (chamado_id,)).fetchone()
        s, u, modelo = self._sugerir(inq, c["cliente"], c["texto"])
        with self.p.banco.da_empresa(empresa) as con:
            con.execute(
                "INSERT INTO rascunhos (chamado_id, situacao, texto,"
                " fontes, alertas, prompt)"
                " VALUES (%s, %s, %s, %s, %s, %s)"
                " ON CONFLICT (chamado_id) DO NOTHING",
                (chamado_id, s.situacao, s.texto,
                 json.dumps(s.fontes),
                 json.dumps(s.alertas, ensure_ascii=False),
                 f"sugerir-resposta/v{VERSAO_PROMPT}"))
        entrada, saida = ((u.tokens_entrada, u.tokens_saida)
                          if u else (0, 0))
        self.p.consumo.registrar(
            self.p.agora(), empresa, "atendimento", "trabalhador",
            s.situacao, modelo if u else "-", entrada, saida,
            self.p.versao)
        return s.situacao

    def _sugerir(self, inq: Inquilino, cliente: str, texto: str):
        sug = self.sugeridores[inq.id]
        try:
            modelo = self.p.modelo_do_mes(inq)   # o orçamento
        except Recusada:                         # esgotado
            return Sugestao("orcamento_esgotado"), None, "-"
        sug.modelo, sug.provedor.ultima = modelo, None
        s = sug.sugerir(texto, self._pedido(inq, cliente, texto))
        return s, sug.provedor.ultima, modelo

    def listar(self, empresa: str) -> list[dict]:
        """Chamados da empresa com rascunho e envio. Sem filtro
        por empresa na consulta: a política de linha filtra."""
        with self.p.banco.da_empresa(empresa) as con:
            return con.execute(
                "SELECT c.id, c.referencia, c.cliente, c.texto,"
                " r.situacao, r.texto AS rascunho, r.fontes,"
                " r.alertas, r.decisao, r.decidido_por,"
                " e.enviado_em IS NOT NULL AS enviado"
                " FROM chamados c"
                " LEFT JOIN rascunhos r ON r.chamado_id = c.id"
                " LEFT JOIN envios e ON e.chamado_id = c.id"
                " ORDER BY c.id").fetchall()

    def aprovar(self, empresa: str, chamado_id: int, por: str,
                texto: str | None = None) -> str:
        """Aprova (ou corrige e aprova) e grava o envio."""
        with self.p.banco.da_empresa(empresa) as con:
            r = con.execute(
                "SELECT texto, decisao FROM rascunhos"
                " WHERE chamado_id = %s FOR UPDATE",
                (chamado_id,)).fetchone()
            if r is None:            # inclusive de outra empresa
                raise Recusada(404, "chamado sem rascunho")
            if r["decisao"]:
                raise Recusada(409, "rascunho já decidido")
            final = texto or r["texto"]
            if not final:
                raise Recusada(422, "sem rascunho: escreva a"
                                    " resposta em texto")
            con.execute(
                "UPDATE rascunhos SET decisao = 'aprovado',"
                " decidido_por = %s WHERE chamado_id = %s",
                (por, chamado_id))
            con.execute(
                "INSERT INTO envios (chamado_id, texto,"
                " aprovado_por) VALUES (%s, %s, %s)",
                (chamado_id, final, por))
        return final
