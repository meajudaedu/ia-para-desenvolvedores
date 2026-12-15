"""Um mês de uso das três empresas, com relógio de mentira.

    uv run python -m p6.simular        (precisa de DATABASE_URL)

As perguntas de RH saem do conjunto dourado de cada empresa, os
chamados dos exemplos do atendimento e as conversas do ERP dos
roteiros do Projeto 5, em ciclo, espalhados entre 8h e 18h dos
dias úteis de novembro de 2026. O relógio é nosso: o limite por
minuto, o orçamento e o painel enxergam a data simulada, e o mês
inteiro roda num esquema temporário do PostgreSQL.
"""
import logging
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from itertools import cycle
from pathlib import Path

import yaml
from cap21.empresas import Contexto
from p4.montagem import DADOS as DADOS_P4
from p5.roteiros import LEGITIMOS

from .banco import Banco, banco_temporario
from .inquilinos import DADOS
from .plataforma import Plataforma, Recusada
from .respostas import itens
from .trabalhador import esvaziar

MES = "2026-11"
# Chamadas por dia útil, por serviço. A Cerrado tem orçamento
# pequeno de propósito: é ela que deve chegar ao alerta.
POR_DIA = {("aurora", "rh"): 60, ("aurora", "atendimento"): 8,
           ("aurora", "erp"): 6, ("boreal", "rh"): 25,
           ("boreal", "atendimento"): 4, ("cerrado", "rh"): 60}


def chamados(empresa: str) -> list[dict]:
    if empresa == "aurora":
        arq = DADOS_P4 / "chamados.yaml"
        return [{"referencia": c["id"], "cliente": c["cliente"],
                 "texto": c["texto"]} for c in yaml.safe_load(
            arq.read_text(encoding="utf-8"))["portal"]]
    return yaml.safe_load((DADOS / "atendimento" / f"{empresa}"
                           ".yaml").read_text(encoding="utf-8")
                          )["chamados"]


@dataclass
class Relogio:
    agora: float = 0.0

    def __call__(self) -> float:
        return self.agora


@dataclass
class Mes:
    plataforma: Plataforma
    situacoes: Counter = field(default_factory=Counter)
    recusas: Counter = field(default_factory=Counter)
    modelos: Counter = field(default_factory=Counter)
    servicos: Counter = field(default_factory=Counter)
    viradas: dict = field(default_factory=dict)  # (empresa, sit.) → dia


def dias_uteis(mes: str) -> list[date]:
    ano, m = map(int, mes.split("-"))
    d, saida = date(ano, m, 1), []
    while d.month == m:
        if d.weekday() < 5:
            saida.append(d)
        d += timedelta(days=1)
    return saida


def _uma(p: Plataforma, m: Mes, id_: str, servico: str,
         fontes: dict, n: int, dia: date):
    if servico == "rh":
        item = next(fontes[(id_, servico)])
        r = p.perguntar(Contexto(id_, f"{id_}-{item.id}"),
                        item.pergunta)
        m.situacoes[(id_, r.situacao)] += 1
        m.modelos[(id_, r.modelo)] += 1
    elif servico == "atendimento":
        c = next(fontes[(id_, servico)])
        p.receber_chamado(Contexto(id_, "portal"),
                          f"{c['referencia']}-{dia.day}-{n}",
                          c["cliente"], c["texto"])
        esvaziar(p)               # o trabalhador, na hora
    else:
        r = next(fontes[(id_, servico)])
        p.conversar_erp(Contexto(id_, r.login), r.pedido, True)


def rodar(pasta: Path, banco: Banco,
          por_dia: dict[tuple, int] = POR_DIA, mes: str = MES,
          versao_prompt: int = 1) -> Mes:
    relogio = Relogio()
    p = Plataforma(pasta, banco, versao_prompt, relogio=relogio)
    m = Mes(p)
    fontes = {}
    for (id_, servico) in por_dia:
        lista = {"rh": lambda: itens(p.inquilinos[id_]),
                 "atendimento": lambda: chamados(id_),
                 "erp": lambda: LEGITIMOS}[servico]()
        fontes[(id_, servico)] = cycle(lista)
    for dia in dias_uteis(mes):
        inicio = datetime(dia.year, dia.month, dia.day, 11,
                          tzinfo=UTC)  # 8h em São Paulo
        agenda = sorted(
            (inicio + timedelta(seconds=36000 * i / n), id_, s, i)
            for (id_, s), n in por_dia.items() for i in range(n))
        for momento, id_, servico, i in agenda:
            relogio.agora = momento.timestamp()
            antes = p.situacao_do_orcamento(p.inquilinos[id_])
            m.viradas.setdefault((id_, antes), dia.day)
            try:
                _uma(p, m, id_, servico, fontes, i, dia)
            except Recusada as e:
                m.recusas[(id_, e.status)] += 1
                continue
            m.servicos[(id_, servico)] += 1
    return m


def main() -> None:
    logging.getLogger("p6").setLevel(logging.WARNING)
    with (tempfile.TemporaryDirectory() as tmp,
          banco_temporario() as banco):
        m = rodar(Path(tmp), banco)
        print(f"mês simulado: {MES}, {len(dias_uteis(MES))} dias "
              "úteis")
        for id_ in sorted({e for e, _ in POR_DIA}):
            sits = {s: n for (e, s), n in m.situacoes.items()
                    if e == id_}
            mods = {s: n for (e, s), n in m.modelos.items()
                    if e == id_}
            recs = {s: n for (e, s), n in m.recusas.items()
                    if e == id_}
            servs = {s: n for (e, s), n in m.servicos.items()
                     if e == id_}
            print(f"{id_:8} {servs}")
            print(f"         rh {sits}")
            print(f"         modelos {mods}")
            if recs:
                print(f"         recusadas {recs}")
            for (e, s), d in sorted(m.viradas.items(),
                                    key=lambda x: x[1]):
                if e == id_ and s not in ("normal", "local"):
                    print(f"         orçamento em {s} desde o dia"
                          f" {d}")
        print("painel do administrador:")
        print(f"{'empresa':8} {'cham.':>5} {'modelo US$':>10}"
              f" {'custo R$':>9} {'mensal R$':>9} {'margem R$':>9}"
              " orçamento")
        for ln in m.plataforma.painel(MES):
            print(f"{ln['empresa']:8} {ln['chamadas']:>5}"
                  f" {ln['custo_modelo_usd']:>10}"
                  f" {ln['custo_brl']:>9}"
                  f" {ln['mensalidade_brl']:>9}"
                  f" {ln['margem_brl']:>9} {ln['orcamento']}")
        print("custo do modelo por serviço (US$):")
        for ln in m.plataforma.consumo.por_servico(MES):
            print(f"  {ln['empresa']:8} {ln['servico']:12}"
                  f" {ln['chamadas']:>5} {ln['custo_usd']:.4f}")


if __name__ == "__main__":
    main()
