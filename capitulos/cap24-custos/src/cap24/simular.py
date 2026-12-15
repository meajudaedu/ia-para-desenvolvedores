"""Um mês de consumo simulado (novembro de 2026).

Os volumes imitam o uso da Aurora, da Boreal e do Atacadista
Cerrado, que está em teste. Os números são inventados, mas os
formatos são os que os provedores devolvem. A semente fixa faz o
mês sair igual em toda execução.

    uv run python -m cap24.simular
"""
import os
import random
from datetime import UTC, date, datetime, timedelta

from cap24 import consumo
from cap24.precos import Uso, carregar

MES = date(2026, 11, 1)
FERIADOS = {date(2026, 11, 2), date(2026, 11, 20)}
VENDEDORES = ["marina", "rafael", "tiago", "helena"]


def dias_uteis(inicio=MES):
    d = inicio
    while d.month == inicio.month:
        if d.weekday() < 5 and d not in FERIADOS:
            yield d
        d += timedelta(days=1)


def instante(r, dia, h0=8, h1=18):
    s = r.randrange(h0 * 3600, h1 * 3600)
    return datetime(dia.year, dia.month, dia.day,
                    tzinfo=UTC) + timedelta(seconds=s)


def portal(r, empresa, usuarios, modelo, dia, por_dia):
    """Perguntas no portal: prefixo fixo de 6 mil tokens."""
    for u in usuarios:
        for _ in range(r.randint(*por_dia)):
            gravou = r.random() < 0.3   # cache venceu (5 min)
            yield consumo.Chamada(
                instante(r, dia), empresa, u, "portal", None,
                modelo, Uso(r.randint(900, 2400),
                            r.randint(150, 450),
                            cache_lido=0 if gravou else 6000,
                            cache_gravado=6000 if gravou else 0))


def extrator(r, empresa, modelo, dia, pedidos, prefixo="ped"):
    """Um pedido por e-mail; 3% repetem a chamada."""
    for i in range(pedidos):
        proc = f"{prefixo}-{dia:%m%d}-{i:04d}"
        for _ in range(2 if r.random() < 0.03 else 1):
            yield consumo.Chamada(
                instante(r, dia, 0, 24), empresa, "sistema",
                "extrator", proc, modelo,
                Uso(r.randint(600, 1800), r.randint(120, 260),
                    cache_lido=1200))


def atendimento(r, dia, chamados):
    """Agente do capítulo 17: o contexto cresce a cada passo."""
    for i in range(chamados):
        proc = f"cham-{dia:%m%d}-{i:03d}"
        quem = r.choice(VENDEDORES)
        historico = 0
        for _ in range(r.randint(3, 8)):
            novo = r.randint(300, 900)
            saida = r.randint(150, 400)
            yield consumo.Chamada(
                instante(r, dia), "aurora", quem, "atendimento",
                proc, "claude-sonnet-5-5",
                Uso(novo, saida, cache_lido=4000 + historico,
                    buscas=1 if r.random() < 0.1 else 0))
            historico += novo + saida


def indexacao(r, dia, documentos, prefixo="doc"):
    for i in range(documentos):
        yield consumo.Chamada(
            instante(r, dia), "aurora", "sistema", "indexacao",
            f"{prefixo}-{dia:%m%d}-{i:04d}",
            "text-embedding-3-small",
            Uso(r.randint(2500, 4500), 0))


def laco_do_cerrado(r):
    """Madrugada de 21/11: uma integração de teste do
    Cerrado reenviou o mesmo e-mail 12 mil vezes, com o modelo
    grande configurado por engano."""
    inicio = datetime(2026, 11, 21, 2, tzinfo=UTC)
    for i in range(12_000):
        yield consumo.Chamada(
            inicio + timedelta(seconds=i / 2), "cerrado",
            "sistema", "extrator", "ped-1121-0001", "gpt-6.2-sol",
            Uso(2600, 300, cache_lido=1200))


def novembro(semente: int = 24):
    r = random.Random(semente)
    for dia in dias_uteis():
        yield from portal(r, "aurora", VENDEDORES,
                          "claude-sonnet-5-5", dia, (20, 35))
        yield from extrator(r, "aurora", "gpt-6-luna", dia, 180)
        yield from atendimento(r, dia, 25)
        yield from indexacao(r, dia, 15)
        yield from portal(r, "boreal", ["carla", "diego", "elis"],
                          "modelo-local-8b", dia, (10, 25))
        yield from extrator(r, "boreal", "modelo-local-8b", dia,
                            120)
        if dia >= date(2026, 11, 9):      # teste do Cerrado
            yield from portal(r, "cerrado", ["ana", "bruno"],
                              "claude-haiku-5-5", dia, (5, 15))
            yield from extrator(r, "cerrado", "gpt-6-luna", dia,
                                30)
    yield from indexacao(r, date(2026, 11, 3), 1200, "base")
    yield from laco_do_cerrado(r)


def main() -> None:
    con = consumo.conectar(os.environ["DATABASE_URL"])
    con.execute("TRUNCATE consumo")
    n = consumo.gravar(con, novembro(), carregar())
    total = consumo.gasto_desde(con, "aurora",
                                datetime(2026, 11, 1, tzinfo=UTC))
    print(f"{n} chamadas gravadas; Aurora: US$ {total:.2f}")


if __name__ == "__main__":
    main()
