"""Um mês de uso das três empresas, com relógio de mentira.

    uv run python -m p6.simular

As perguntas saem do conjunto dourado de cada empresa, em ciclo,
espalhadas entre 8h e 18h dos dias úteis de novembro de 2026. O
relógio é nosso: o limite por minuto, o orçamento e o painel
enxergam a data simulada, e o mês inteiro roda em segundos.
"""
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from itertools import cycle
from pathlib import Path

from cap21.empresas import Contexto

from .plataforma import Plataforma, Recusada
from .respostas import itens

MES = "2026-11"
# Perguntas por dia útil. A Cerrado tem orçamento pequeno de
# propósito: é ela que deve chegar ao alerta.
POR_DIA = {"aurora": 60, "boreal": 25, "cerrado": 60}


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
    viradas: dict = field(default_factory=dict)  # (empresa, sit.) → dia


def dias_uteis(mes: str) -> list[date]:
    ano, m = map(int, mes.split("-"))
    d, saida = date(ano, m, 1), []
    while d.month == m:
        if d.weekday() < 5:
            saida.append(d)
        d += timedelta(days=1)
    return saida


def rodar(pasta: Path, por_dia: dict[str, int] = POR_DIA,
          mes: str = MES, versao_prompt: int = 1) -> Mes:
    relogio = Relogio()
    p = Plataforma(pasta, versao_prompt, relogio=relogio)
    m = Mes(p)
    perguntas = {id_: cycle(itens(inq))
                 for id_, inq in p.inquilinos.items()}
    for dia in dias_uteis(mes):
        inicio = datetime(dia.year, dia.month, dia.day, 11,
                          tzinfo=UTC)  # 8h em São Paulo
        agenda = sorted(
            (inicio + timedelta(seconds=36000 * i / n), id_)
            for id_, n in por_dia.items() for i in range(n))
        for momento, id_ in agenda:
            relogio.agora = momento.timestamp()
            item = next(perguntas[id_])
            ctx = Contexto(id_, f"{id_}-{item.id}")
            antes = p.situacao_do_orcamento(p.inquilinos[id_])
            m.viradas.setdefault((id_, antes), dia.day)
            try:
                r = p.perguntar(ctx, item.pergunta)
            except Recusada as e:
                m.recusas[(id_, e.status)] += 1
                continue
            m.situacoes[(id_, r.situacao)] += 1
            m.modelos[(id_, r.modelo)] += 1
    return m


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        m = rodar(Path(tmp))
        print(f"mês simulado: {MES}, {len(dias_uteis(MES))} dias "
              "úteis")
        for id_ in POR_DIA:
            sits = {s: n for (e, s), n in m.situacoes.items()
                    if e == id_}
            mods = {s: n for (e, s), n in m.modelos.items()
                    if e == id_}
            recs = {s: n for (e, s), n in m.recusas.items()
                    if e == id_}
            print(f"{id_:8} {sits}")
            print(f"         modelos {mods}")
            if recs:
                print(f"         recusadas {recs}")
            for (e, s), d in sorted(m.viradas.items(),
                                    key=lambda x: x[1]):
                if e == id_ and s not in ("normal", "local"):
                    print(f"         orçamento em {s} desde o dia"
                          f" {d}")
        print("painel do administrador:")
        print(f"{'empresa':8} {'perg.':>5} {'modelo US$':>10}"
              f" {'custo R$':>9} {'mensal R$':>9} {'margem R$':>9}"
              " orçamento")
        for ln in m.plataforma.painel(MES):
            print(f"{ln['empresa']:8} {ln['perguntas']:>5}"
                  f" {ln['custo_modelo_usd']:>10}"
                  f" {ln['custo_brl']:>9}"
                  f" {ln['mensalidade_brl']:>9}"
                  f" {ln['margem_brl']:>9} {ln['orcamento']}")


if __name__ == "__main__":
    main()
