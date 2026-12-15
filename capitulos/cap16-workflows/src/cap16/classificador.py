"""A decisão da triagem, em cascata: regra, TF-IDF e modelo.

Regra que casa com uma fila só decide sozinha. Depois vem o
TF-IDF do capítulo 15, que devolve uma probabilidade. Abaixo do
limiar, um modelo de linguagem pode dar uma segunda opinião; se
concordar, o chamado segue. Se discordar, uma pessoa decide.
"""
import csv
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from cap07.biblioteca import Prompt, carregar, renderizar

from .regras import FILAS, filas_por_regra

RAIZ = Path(__file__).resolve().parents[4]
DADOS = RAIZ / "capitulos" / "cap15-fine-tuning" / "dados"


@dataclass(frozen=True)
class Decisao:
    fila: str | None      # sugestão; None se ninguém arriscou
    confianca: float
    origem: str           # regra, tfidf ou tfidf+modelo
    automatico: bool


def ler(arquivo: Path) -> tuple[list[str], list[str]]:
    with arquivo.open(encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    return ([l["texto"] for l in linhas],
            [l["fila"] for l in linhas])


class Tfidf:
    def __init__(self, arquivo: Path = DADOS / "treino.csv"):
        textos, filas = ler(arquivo)
        self.modelo = make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2),
                            sublinear_tf=True),
            LogisticRegression(max_iter=2000, alpha=0.1))
        self.modelo.fit(textos, filas)

    def classificar(self, texto: str) -> tuple[str, float]:
        proba = self.modelo.predict_proba([texto])[0]
        melhor = proba.argmax()
        fila = str(self.modelo.classes_[melhor])
        return fila, float(proba[melhor])


class SegundaOpiniao:
    """Consulta um modelo de linguagem com o prompt guardado."""

    def __init__(self, provedor, modelo: str,
                 prompt: Prompt | None = None):
        self.provedor = provedor
        self.modelo = modelo
        self.prompt = prompt or carregar("triar-chamado", 1)

    def opinar(self, texto: str) -> str | None:
        msgs = renderizar(self.prompt, chamado=texto)
        r = self.provedor.gerar(msgs, modelo=self.modelo,
                                max_tokens=self.prompt.max_tokens)
        palavra = r.texto.strip().lower()
        return palavra if palavra in FILAS else None


class Cascata:
    def __init__(self, tfidf: Tfidf, limiar: float,
                 opiniao: SegundaOpiniao | None = None,
                 regras: bool = True):
        self.tfidf = tfidf
        self.limiar = limiar
        self.opiniao = opiniao
        self.regras = regras

    def decidir(self, texto: str) -> Decisao:
        pela_regra = filas_por_regra(texto) if self.regras else ()
        if len(pela_regra) == 1:
            return Decisao(pela_regra.pop(), 1.0, "regra", True)
        fila, confianca = self.tfidf.classificar(texto)
        if confianca >= self.limiar:
            return Decisao(fila, confianca, "tfidf", True)
        if self.opiniao is None:
            return Decisao(fila, confianca, "tfidf", False)
        concorda = self.opiniao.opinar(texto) == fila
        return Decisao(fila, confianca, "tfidf+modelo", concorda)
