"""Leitura dos chamados e separação de treino e validação."""
import csv
import random
from pathlib import Path

DADOS = Path(__file__).resolve().parents[2] / "dados"
FILAS = ["comercial", "financeiro", "fiscal", "logistica", "sistema"]


def carregar(parte: str) -> tuple[list[str], list[int]]:
    with open(DADOS / f"{parte}.csv", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    return ([l["texto"] for l in linhas],
            [FILAS.index(l["fila"]) for l in linhas])


def separar(textos, rotulos, fracao: float = 0.15,
            semente: int = 15):
    """Validação sorteada dentro do treino, por fila."""
    sorteio = random.Random(semente)
    treino, validacao = ([], []), ([], [])
    for fila in range(len(FILAS)):
        idx = [i for i, r in enumerate(rotulos) if r == fila]
        sorteio.shuffle(idx)
        corte = round(len(idx) * fracao)
        for destino, parte in ((validacao, idx[:corte]),
                               (treino, idx[corte:])):
            destino[0].extend(textos[i] for i in parte)
            destino[1].extend(rotulos[i] for i in parte)
    return treino, validacao
