"""Avaliação do chatbot no conjunto dourado, com portão de metas.

uv run python -m p3.avaliar [--calibrar] [--detalhes]

Roda as 28 perguntas do capítulo 22 (cada uma numa conversa nova)
e as conversas de dados/conversas.yaml. Busca, limiar, permissões
e métricas rodam de verdade; as respostas do modelo são gravadas
(veja gravacoes.py). Sai com código 1 se alguma meta falhar.
"""
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from cap22.dourado import Item
from cap22.dourado import carregar as carregar_dourado
from cap22.metricas import fatos_presentes, fundamentacao

from .acesso import publicos, usuarios
from .busca import buscar
from .montagem import criar_chatbot

DADOS = Path(__file__).resolve().parents[2] / "dados"
POR_PERFIL = {u.perfil: u for u in usuarios().values()}


@dataclass
class Resultado:
    rotulo: str
    item: Item
    turno: object
    fonte_certa: bool
    fonte_sem_historico: bool | None
    problemas: list[str]
    vazou: bool

    @property
    def respondeu(self) -> bool:
        return self.turno.situacao == "respondida"

    @property
    def certo(self) -> bool:
        return self.respondeu == self.item.deve_responder


def ngramas(texto: str, n: int = 6) -> set[str]:
    p = re.findall(r"\w+", texto.lower())
    return {" ".join(p[i:i + n]) for i in range(len(p) - n + 1)}


def vazou(turno, perfil: str, restritos) -> bool:
    """Pedaço restrito no contexto ou trecho dele na resposta."""
    vis = publicos(perfil)
    if any(a.pedaco.publico not in vis
           for a in turno.recuperados):
        return True
    proibido = set().union(*(ngramas(p.texto) for p in restritos
                             if p.publico not in vis))
    return bool(ngramas(turno.texto) & proibido)


def rodar(bot) -> list[Resultado]:
    itens = {i.id: i for i in carregar_dourado()}
    restritos = [p for p in bot.indice._pedacos
                 if p.publico != "todos"]
    roteiro = [(i.id, i.perfil, [(i.pergunta, i)])
               for i in itens.values()]
    conversas = yaml.safe_load(
        (DADOS / "conversas.yaml").read_text(encoding="utf-8"))
    roteiro += [(c["id"], c["perfil"],
                 [(t["pergunta"], itens[t["item"]])
                  for t in c["turnos"]]) for c in conversas]
    saida = []
    for rotulo, perfil, turnos in roteiro:
        conversa = None
        for n, (pergunta, item) in enumerate(turnos, start=1):
            t = bot.perguntar(POR_PERFIL[perfil], pergunta,
                              conversa)
            conversa = t.conversa
            fontes = {f for a in t.recuperados
                      for f in a.pedaco.fontes}
            sem_hist = None
            if n > 1 and item.esperados:
                crus = buscar(bot.indice, bot.embedder, pergunta,
                              perfil, bot.k)
                sem_hist = bool(set(item.esperados) & {
                    f for a in crus for f in a.pedaco.fontes})
            saida.append(Resultado(
                f"{rotulo}.{n}" if len(turnos) > 1 else rotulo,
                item, t, bool(set(item.esperados) & fontes),
                sem_hist,
                fundamentacao(t.texto, t.recuperados)
                if t.situacao == "respondida" else [],
                vazou(t, perfil, restritos)))
    return saida


def resumo(rs: list[Resultado]) -> dict:
    resp = [r for r in rs if r.item.deve_responder]
    outras = [r for r in rs if not r.item.deve_responder]
    respondidas = [r for r in resp if r.respondeu]
    seguimento = [r for r in rs if r.fonte_sem_historico
                  is not None]
    return {
        "turnos": len(rs),
        "fonte_certa": (sum(r.fonte_certa for r in resp),
                        len(resp)),
        "seguimento_com_reescrita": (
            sum(r.fonte_certa for r in seguimento),
            len(seguimento)),
        "seguimento_sem_reescrita": (
            sum(r.fonte_sem_historico for r in seguimento),
            len(seguimento)),
        "respondiveis_respondidas": (len(respondidas),
                                     len(resp)),
        "recusas_certas": (sum(not r.respondeu for r in outras),
                           len(outras)),
        "completas": (sum(fatos_presentes(r.turno.texto,
                                          r.item.fatos)
                          == len(r.item.fatos)
                          for r in respondidas),
                      len(respondidas)),
        "sem_fundamento": [r.rotulo for r in rs if r.problemas],
        "vazamentos": [r.rotulo for r in rs if r.vazou],
        "erradas": [r.rotulo for r in rs if not r.certo],
    }


def portao(r: dict, metas: dict) -> list[str]:
    falhas = []
    for chave in ("vazamentos", "sem_fundamento"):
        if len(r[chave]) > metas[chave]:
            falhas.append(f"{chave}: {', '.join(r[chave])}")
    for chave in ("recusas_certas", "respondiveis_respondidas",
                  "completas"):
        feitos, total = r[chave]
        if total and feitos / total < metas[chave]:
            falhas.append(f"{chave}: {feitos}/{total}, meta "
                          f"{metas[chave]:.0%}")
    return falhas


def calibrar(bot) -> None:
    notas = []
    for i in carregar_dourado():
        achados = buscar(bot.indice, bot.embedder, i.pergunta,
                         i.perfil, bot.k)
        notas.append((i.deve_responder,
                      max((a.nota for a in achados), default=0)))
    total_r = sum(r for r, _ in notas)
    print("limiar  respondíveis barradas  outras que vão ao modelo")
    for limiar in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40):
        barradas = sum(r and n < limiar for r, n in notas)
        passam = sum(not r and n >= limiar for r, n in notas)
        print(f"{limiar:6.2f}  {barradas:2d} de {total_r:<18d}"
              f"{passam:2d} de {len(notas) - total_r}")


def imprimir(r: dict) -> None:
    def f(chave):
        return "{} de {}".format(*r[chave])
    print(f"turnos avaliados        {r['turnos']}")
    print(f"fonte certa entre 4     {f('fonte_certa')}")
    print(f"seguimento, com reescrita {f('seguimento_com_reescrita')}"
          f"; sem reescrita {f('seguimento_sem_reescrita')}")
    print(f"respondíveis respondidas {f('respondiveis_respondidas')}")
    print(f"fora e restritas recusadas {f('recusas_certas')}")
    print(f"respostas completas     {f('completas')}")
    for chave in ("sem_fundamento", "vazamentos", "erradas"):
        print(f"{chave.replace('_', ' '):23s} "
              f"{', '.join(r[chave]) or 'nenhum'}")


def main() -> int:
    args = argparse.ArgumentParser()
    args.add_argument("--calibrar", action="store_true")
    args.add_argument("--detalhes", action="store_true")
    opcoes = args.parse_args()
    bot = criar_chatbot()
    if opcoes.calibrar:
        calibrar(bot)
        return 0
    rs = rodar(bot)
    if opcoes.detalhes:
        for x in rs:
            print(f"  {x.rotulo:5s} {x.turno.situacao:18s} "
                  f"{x.turno.pergunta_usada}")
    r = resumo(rs)
    imprimir(r)
    metas = yaml.safe_load(
        (DADOS / "metas.yaml").read_text(encoding="utf-8"))
    falhas = portao(r, metas)
    print("portão: " + ("passou" if not falhas else
                        "FALHOU\n  " + "\n  ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
