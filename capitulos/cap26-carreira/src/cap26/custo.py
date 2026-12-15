"""Custo mensal de uma proposta, com a tabela do capítulo 24.

    uv run python -m cap26.custo exemplo/ipe/volumes.toml

O volume vem da entrevista com o cliente; os tokens por chamada
vêm de uma medição (no exemplo, a do Projeto 2). A conta é a do
capítulo 24: tokens médios vezes o volume do mês, mais a folga
para reprocessamento. O resultado sai em dólar, com a data da
tabela de preços; a conversão para reais usa a cotação do dia em
que a proposta for assinada.
"""
import argparse
import tomllib
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from cap24.precos import Tabela, carregar
from cap24.viabilidade import estimar_mensal


@dataclass(frozen=True)
class Volumes:
    cliente: str
    chamadas_dia: int
    dias: int
    reprocesso: Decimal
    entrada: int
    saida: int
    origem: str
    modelos: tuple[str, ...]


def ler(arquivo: Path) -> Volumes:
    v = tomllib.loads(arquivo.read_text(encoding="utf-8"))
    return Volumes(
        v["cliente"]["nome"], v["volume"]["chamadas_dia"],
        v["volume"]["dias_uteis"],
        Decimal(v["volume"]["reprocessamento"]),
        v["tokens"]["entrada"], v["tokens"]["saida"],
        v["tokens"]["origem"], tuple(v["modelos"]["candidatos"]))


def centavos(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), ROUND_HALF_UP)


def mensal(t: Tabela, vol: Volumes, modelo: str) -> Decimal:
    base = estimar_mensal(t.modelos[modelo], vol.chamadas_dia,
                          vol.dias, vol.entrada, vol.saida)
    return base * (1 + vol.reprocesso)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="cap26.custo")
    ap.add_argument("volumes", type=Path)
    ap.add_argument("--hoje", type=date.fromisoformat,
                    default=date.today())
    args = ap.parse_args(argv)
    tabela, vol = carregar(), ler(args.volumes)
    data = tabela.consultado_em.strftime("%d/%m/%Y")
    print(f"{vol.cliente}: {vol.chamadas_dia} chamadas por dia, "
          f"{vol.dias} dias")
    print(f"folga para reenvio: {vol.reprocesso:.0%}")
    print(f"tokens por chamada: {vol.entrada} de entrada, "
          f"{vol.saida} de saída")
    print(f"origem dos tokens: {vol.origem}")
    print(f"preços consultados em {data}")
    if tabela.vencida(args.hoje):
        print("ATENÇÃO: tabela com mais de 90 dias; confira")
    for modelo in vol.modelos:
        valor = centavos(mensal(tabela, vol, modelo))
        print(f"  {modelo:18} US$ {valor:>6} por mês")


if __name__ == "__main__":
    main()
