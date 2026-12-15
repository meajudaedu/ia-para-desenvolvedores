"""Métricas de acerto da busca contra um conjunto de perguntas.

acerto@k: fração das perguntas com um trecho esperado entre os k
primeiros. MRR: média de 1/posição do primeiro trecho esperado
(0 quando não aparece entre os 10 primeiros).
"""
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

DADOS = Path(__file__).resolve().parents[2] / "dados"


@dataclass(frozen=True)
class Pergunta:
    texto: str
    esperados: tuple[str, ...]
    tipo: str          # parafrase ou literal


def carregar(arquivo: Path = DADOS / "perguntas.yaml"
             ) -> list[Pergunta]:
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    return [Pergunta(p["pergunta"], tuple(p["esperados"]),
                     p["tipo"]) for p in dados]


def posicao(achados: Sequence[str],
            esperados: Sequence[str]) -> int | None:
    for i, ident in enumerate(achados, start=1):
        if ident in esperados:
            return i
    return None


@dataclass(frozen=True)
class Placar:
    acerto1: float
    acerto5: float
    mrr: float
    erros: tuple[str, ...]


def medir(buscar: Callable[[str], list[str]],
          perguntas: Sequence[Pergunta]) -> Placar:
    a1 = a5 = rr = 0.0
    erros = []
    for p in perguntas:
        pos = posicao(buscar(p.texto)[:10], p.esperados)
        a1 += pos == 1
        a5 += pos is not None and pos <= 5
        rr += 1 / pos if pos else 0
        if pos is None or pos > 5:
            erros.append(p.texto)
    n = len(perguntas)
    return Placar(a1 / n, a5 / n, rr / n, tuple(erros))
