"""Modelos de embeddings: o texto entra, um vetor unitário sai.

Todos os vetores saem normalizados (comprimento 1). Assim, a
similaridade de cosseno é o produto escalar, e a distância de
cosseno do pgvector (<=>) é 1 menos esse produto.
"""
import hashlib
import os
import re
import unicodedata
from collections.abc import Sequence
from typing import Literal, Protocol

import numpy as np

Uso = Literal["documento", "consulta"]
MODELO_LOCAL = ("sentence-transformers/"
                "paraphrase-multilingual-MiniLM-L12-v2")


class Embedder(Protocol):
    nome: str
    dimensoes: int

    def vetorizar(self, textos: Sequence[str],
                  uso: Uso = "documento") -> np.ndarray:
        """Uma linha por texto, cada uma com norma 1."""
        ...


def normalizar(m: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(m, axis=1, keepdims=True)
    return (m / np.where(normas == 0, 1, normas)).astype(
        np.float32)


class EmbedderLocal:
    """Modelo da biblioteca sentence-transformers, na sua máquina.

    O modelo é baixado do Hugging Face na primeira vez. Alguns
    modelos pedem um prefixo diferente para consulta e documento;
    informe-os em prefixos=("query: ", "passage: ").
    """

    def __init__(self, modelo: str = MODELO_LOCAL,
                 prefixos: tuple[str, str] = ("", "")) -> None:
        from sentence_transformers import SentenceTransformer
        self._st = SentenceTransformer(modelo, device="cpu")
        self.nome = modelo.rstrip("/").split("/")[-1]
        self.dimensoes = (
            self._st.get_embedding_dimension())
        self._prefixos = prefixos

    def vetorizar(self, textos, uso="documento"):
        p = self._prefixos[0 if uso == "consulta" else 1]
        m = self._st.encode([p + t for t in textos],
                            batch_size=32,
                            convert_to_numpy=True)
        return normalizar(m)


class EmbedderOllama:
    """Modelo de embeddings servido pelo Ollama (/api/embed)."""

    def __init__(self, modelo: str, dimensoes: int,
                 host: str | None = None) -> None:
        import httpx
        self.nome, self.dimensoes = modelo, dimensoes
        self._http = httpx.Client(
            base_url=host or os.environ.get(
                "OLLAMA_HOST", "http://127.0.0.1:11434"),
            timeout=120)

    def vetorizar(self, textos, uso="documento"):
        r = self._http.post("/api/embed", json={
            "model": self.nome, "input": list(textos)})
        r.raise_for_status()
        return normalizar(np.array(r.json()["embeddings"]))


class EmbedderOpenAI:
    """Embeddings da API da OpenAI, com a dimensão escolhida."""

    def __init__(self, modelo: str = "text-embedding-3-small",
                 dimensoes: int = 512) -> None:
        from openai import OpenAI
        self._cliente = OpenAI(max_retries=2, timeout=30)
        self.nome, self.dimensoes = modelo, dimensoes

    def vetorizar(self, textos, uso="documento"):
        r = self._cliente.embeddings.create(
            model=self.nome, input=list(textos),
            dimensions=self.dimensoes)
        return normalizar(np.array([d.embedding for d in r.data]))


class EmbedderSimulado:
    """Vetor por hashing de palavras e de pedaços de palavras.

    Não entende sentido nenhum: serve para os testes rodarem sem
    baixar modelo. Textos com as mesmas palavras ficam próximos.
    """

    nome = "simulado"

    def __init__(self, dimensoes: int = 256) -> None:
        self.dimensoes = dimensoes

    def _pedacos(self, texto: str) -> list[str]:
        t = unicodedata.normalize("NFKD", texto.lower())
        t = t.encode("ascii", "ignore").decode()
        palavras = re.findall(r"[a-z0-9]{3,}", t)
        return palavras + [p[i:i + 4] for p in palavras
                           for i in range(len(p) - 3)]

    def vetorizar(self, textos, uso="documento"):
        m = np.zeros((len(textos), self.dimensoes))
        for i, texto in enumerate(textos):
            for p in self._pedacos(texto):
                h = hashlib.blake2b(p.encode(), digest_size=4)
                m[i, int.from_bytes(h.digest()) %
                  self.dimensoes] += 1
        return normalizar(m)


def criar_embedder(nome: str | None = None) -> Embedder:
    """Escolhe pelo AURORA_EMBEDDINGS (padrão: simulado)."""
    nome = nome or os.environ.get("AURORA_EMBEDDINGS", "simulado")
    modelo = os.environ.get("AURORA_EMBEDDINGS_MODELO")
    match nome:
        case "local":
            return EmbedderLocal(modelo or MODELO_LOCAL)
        case "ollama":
            dim = int(os.environ["AURORA_EMBEDDINGS_DIMENSOES"])
            return EmbedderOllama(modelo or "embeddinggemma", dim)
        case "openai":
            return EmbedderOpenAI(modelo or "text-embedding-3-small")
        case "simulado":
            return EmbedderSimulado()
    raise ValueError(f"embeddings desconhecido: {nome}")
