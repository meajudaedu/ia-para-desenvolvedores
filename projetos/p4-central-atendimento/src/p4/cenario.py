"""Um dia da central, com as falhas que derrubam um atendimento.

O portal repete três chamados (não recebeu a resposta a tempo) e
alguém manda um com a assinatura errada. A caixa de e-mail é lida
duas vezes. O modelo falha nas primeiras chamadas, e um
trabalhador morre segurando uma tarefa. Depois, a fila inteira é
reprocessada. O relógio é simulado, para o prazo de posse vencer
sem esperar um minuto de verdade.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from aurora_ia import ErroTransitorio
from cap16.api import assinatura, criar_app
from cap16.fila import PRAZO, contagem, pegar
from fastapi.testclient import TestClient

from .banco import abrir
from .caixa import ler_caixa
from .montagem import DADOS, criar_cascata, criar_erp
from .montagem import criar_sugeridor
from .passo import processar
from .pedidos import nomes_dos_clientes

SEGREDO = b"segredo-de-teste"
INICIO = 1_797_253_200.0       # 14/12/2026, 9h em Brasília


class Relogio:
    def __init__(self) -> None:
        self.agora = INICIO

    def __call__(self) -> float:
        return self.agora


class Instavel:
    """Repassa ao provedor, mas falha nas primeiras chamadas."""

    def __init__(self, provedor, falhas: int) -> None:
        self.provedor, self.falhas = provedor, falhas
        self.chamadas = 0

    def gerar(self, mensagens, **kw):
        self.chamadas += 1
        if self.falhas > 0:
            self.falhas -= 1
            raise ErroTransitorio("provedor fora do ar (simulado)")
        return self.provedor.gerar(mensagens, **kw)


@dataclass
class Central:
    con: object
    erp: object
    cascata: object
    sugeridor: object
    relogio: Relogio
    respostas: list[int] = field(default_factory=list)

    def esvaziar(self) -> None:
        while True:
            t = pegar(self.con, self.relogio())
            if t is None:
                pendentes = {"pendente", "em_andamento"} & set(
                    contagem(self.con))
                if not pendentes:
                    return
                self.relogio.agora += PRAZO + 1   # espera vencer
                continue
            processar(self.con, self.erp, t, self.cascata,
                      self.sugeridor, self.relogio())


def chamados() -> dict:
    return yaml.safe_load((DADOS / "chamados.yaml")
                          .read_text(encoding="utf-8"))


def montar(pasta: Path, falhas: int = 3) -> Central:
    relogio = Relogio()
    sugeridor = criar_sugeridor()
    sugeridor.provedor = Instavel(sugeridor.provedor, falhas)
    return Central(abrir(pasta / "central.sqlite"), criar_erp(),
                   criar_cascata(), sugeridor, relogio)


def postar(http, chamado: dict, agora: float,
           estragar: bool = False) -> int:
    """O que o portal faz: assina corpo e carimbo, e posta."""
    corpo = json.dumps(chamado, ensure_ascii=False).encode()
    ts = str(int(agora))
    assin = assinatura(SEGREDO, ts, corpo)
    if estragar:
        assin = assin[:-4] + "0000"
    return http.post("/webhooks/portal/chamados", content=corpo,
                     headers={"Content-Type": "application/json",
                              "X-Aurora-Timestamp": ts,
                              "X-Aurora-Assinatura": assin}
                     ).status_code


def receber_tudo(central: Central, pasta: Path) -> None:
    app = criar_app(pasta / "central.sqlite", SEGREDO, "token",
                    central.cascata, relogio=central.relogio)
    lista = [{"id_externo": c["id"], "cliente": c["cliente"],
              "texto": c["texto"]} for c in chamados()["portal"]]
    with TestClient(app) as http:
        for c in lista + lista[:3]:          # três repetidos
            central.respostas.append(
                postar(http, c, central.relogio()))
        forjado = dict(lista[0], id_externo="P-9999")
        central.respostas.append(
            postar(http, forjado, central.relogio(), estragar=True))
    nomes = nomes_dos_clientes(central.erp)
    for _ in range(2):                       # caixa lida duas vezes
        ler_caixa(central.con, DADOS / "emails", nomes,
                  central.relogio())


def trabalhador_morre(central: Central) -> int:
    """Pega uma tarefa e some sem concluir. Devolve o id."""
    return pegar(central.con, central.relogio()).id


def reprocessar_tudo(central: Central) -> int:
    """Devolve todas as tarefas à fila. Conta gerações novas."""
    antes = central.sugeridor.provedor.chamadas
    with central.con:
        central.con.execute(
            "UPDATE tarefas SET situacao = 'pendente',"
            " tentativas = 0, disponivel_em = ?",
            (central.relogio(),))
    central.esvaziar()
    return central.sugeridor.provedor.chamadas - antes


def um(con, sql: str, *args):
    return con.execute(sql, args).fetchone()[0]


def alertas(con) -> dict[str, list[str]]:
    return {r["referencia"]: json.loads(r["alertas"])
            for r in con.execute("SELECT referencia, alertas"
                                 " FROM rascunhos ORDER BY rowid")
            if json.loads(r["alertas"])}
