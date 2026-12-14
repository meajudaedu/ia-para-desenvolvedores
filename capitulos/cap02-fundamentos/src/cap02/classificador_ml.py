"""Classificador de chamados com machine learning tradicional (scikit-learn)."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def criar_modelo() -> Pipeline:
    return Pipeline([
        # Transforma cada chamado num vetor de pesos de palavras e pares de palavras.
        ("tfidf", TfidfVectorizer(lowercase=True, strip_accents="unicode", ngram_range=(1, 2), min_df=2)),
        # Aprende, a partir dos exemplos rotulados, quanto cada palavra pesa em cada categoria.
        ("classificador", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
