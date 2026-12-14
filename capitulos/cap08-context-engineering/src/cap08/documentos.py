"""Trechos da documentação da Aurora e uma busca por palavras.

A busca é BM25, que pontua cada trecho pelas palavras da pergunta
que ele contém, dando mais peso às palavras raras. É simples e
não entende sinônimos; o capítulo 13 troca isso por embeddings.
"""
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
PASTA = RAIZ / "aurora" / "documentos"
FORA_DA_BUSCA = {"README.md", "regras-do-projeto.md"}
VAZIAS = set("""a o as os de da do das dos e em no na nos nas
um uma para por com que se ao aos como qual quais fica ser sao
foi mais menos sem sobre isso esse essa este esta pelo pela
""".split())


@dataclass(frozen=True)
class Trecho:
    fonte: str       # arquivo#seção
    texto: str


def carregar_trechos(pasta: Path = PASTA) -> list[Trecho]:
    trechos = []
    for arquivo in sorted(pasta.glob("*.md")):
        if arquivo.name in FORA_DA_BUSCA:
            continue
        texto = arquivo.read_text(encoding="utf-8")
        for bloco in texto.split("\n## ")[1:]:
            titulo, _, corpo = bloco.partition("\n")
            trechos.append(Trecho(f"{arquivo.name}#{titulo}",
                                  corpo.strip()))
    return trechos


def palavras(texto: str) -> list[str]:
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    sem_acento = sem_acento.encode("ascii", "ignore").decode()
    termos = re.findall(r"[a-z0-9]+", sem_acento)
    return [t[:-1] if len(t) > 4 and t.endswith("s") else t
            for t in termos if len(t) > 1 and t not in VAZIAS]


class Buscador:
    def __init__(self, trechos: list[Trecho],
                 k1: float = 1.5, b: float = 0.75) -> None:
        self.trechos = trechos
        self.k1, self.b = k1, b
        self._termos = [Counter(palavras(t.fonte + " " + t.texto))
                        for t in trechos]
        self._media = (sum(sum(c.values()) for c in self._termos)
                       / max(1, len(trechos)))
        n = len(trechos)
        docs_com = Counter(p for c in self._termos for p in c)
        self._idf = {p: math.log(1 + (n - d + 0.5) / (d + 0.5))
                     for p, d in docs_com.items()}

    def buscar(self, consulta: str) -> list[tuple[float, Trecho]]:
        termos = set(palavras(consulta))
        notas = []
        for trecho, contagem in zip(self.trechos, self._termos):
            tamanho = sum(contagem.values())
            nota = 0.0
            norma = 1 - self.b + self.b * tamanho / self._media
            for p in termos & contagem.keys():
                f = contagem[p]
                nota += (self._idf[p] * f * (self.k1 + 1)
                         / (f + self.k1 * norma))
            if nota > 0:
                notas.append((round(nota, 2), trecho))
        return sorted(notas, key=lambda x: -x[0])
