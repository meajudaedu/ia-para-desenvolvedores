"""Leitura dos chamados rotulados da Aurora e divisão em treino e teste."""
import csv
from dataclasses import dataclass
from pathlib import Path

from sklearn.model_selection import StratifiedGroupKFold, train_test_split

ARQUIVO = Path(__file__).resolve().parents[4] / "aurora" / "chamados" / "chamados.csv"
CATEGORIAS = ("financeiro", "logistica", "sistema", "comercial")


@dataclass(frozen=True)
class Divisao:
    x_treino: list[str]
    x_teste: list[str]
    y_treino: list[str]
    y_teste: list[str]


def carregar_chamados(arquivo: Path = ARQUIVO) -> tuple[list[str], list[str], list[str]]:
    """Devolve textos, categorias e a frase-modelo de onde cada chamado saiu."""
    with arquivo.open(encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    return [l["texto"] for l in linhas], [l["categoria"] for l in linhas], [l["modelo"] for l in linhas]


def dividir_aleatorio(textos, rotulos) -> Divisao:
    """Divisão ingênua: a mesma frase-modelo pode cair no treino e no teste."""
    return Divisao(*train_test_split(textos, rotulos, test_size=0.25, stratify=rotulos, random_state=42))


def dividir_por_modelo(textos, rotulos, grupos) -> Divisao:
    """Divisão honesta: o teste só tem frases-modelo que o classificador nunca viu."""
    divisor = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42)
    treino, teste = next(divisor.split(textos, rotulos, grupos))
    pegar = lambda lista, idx: [lista[i] for i in idx]
    return Divisao(pegar(textos, treino), pegar(textos, teste), pegar(rotulos, treino), pegar(rotulos, teste))
