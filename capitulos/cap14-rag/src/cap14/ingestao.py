"""Leitura e fatiamento dos documentos do manual.

Cada formato tem seu leitor; todos devolvem um Documento com as
seções em ordem e os metadados (público e data de revisão).
"""
import re
from collections.abc import Iterator
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[4]
PASTA = RAIZ / "aurora" / "documentos" / "manual"


@dataclass(frozen=True)
class Documento:
    arquivo: str
    titulo: str
    publico: str          # todos ou gestores
    atualizado: str       # AAAA-MM-DD
    secoes: tuple[tuple[str, str], ...]


def ler_markdown(arquivo: str, bruto: str) -> Documento:
    _, cabecalho, corpo = bruto.split("---\n", 2)
    meta = yaml.safe_load(cabecalho)
    secoes = []
    for bloco in corpo.split("\n## ")[1:]:
        titulo, _, texto = bloco.partition("\n")
        secoes.append((titulo.strip(), " ".join(texto.split())))
    return Documento(arquivo, meta["titulo"], meta["publico"],
                     str(meta["atualizado"]), tuple(secoes))


class _LeitorHTML(HTMLParser):
    """Guarda meta, h1, h2 e o texto de p e li; ignora menu e
    rodapé, que repetem em toda página e só atrapalham a busca."""

    IGNORAR = {"nav", "footer", "script", "style"}

    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.titulo, self.secoes = "", []
        self._pilha: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and "name" in a:
            self.meta[a["name"]] = a.get("content", "")
        self._pilha.append(tag)

    def handle_endtag(self, tag):
        while self._pilha and self._pilha.pop() != tag:
            pass

    def handle_data(self, dados):
        if self.IGNORAR & set(self._pilha) or not dados.strip():
            return
        tag = next((t for t in reversed(self._pilha)
                    if t in {"h1", "h2", "p", "li"}), None)
        if tag == "h1":
            self.titulo += dados.strip()
        elif tag == "h2":
            self.secoes.append([dados.strip(), ""])
        elif tag in {"p", "li"} and self.secoes:
            self.secoes[-1][1] += dados


def ler_html(arquivo: str, bruto: str) -> Documento:
    leitor = _LeitorHTML()
    leitor.feed(bruto)
    secoes = tuple((t, " ".join(x.split()))
                   for t, x in leitor.secoes)
    return Documento(arquivo, leitor.titulo,
                     leitor.meta.get("publico", "gestores"),
                     leitor.meta.get("atualizado", ""), secoes)


LEITORES = {".md": ler_markdown, ".html": ler_html}


def carregar(pasta: Path = PASTA) -> list[Documento]:
    documentos = []
    for caminho in sorted(pasta.iterdir()):
        leitor = LEITORES.get(caminho.suffix)
        if leitor is None or caminho.name == "README.md":
            continue
        bruto = caminho.read_text(encoding="utf-8")
        documentos.append(leitor(caminho.name, bruto))
    return documentos


@dataclass(frozen=True)
class Pedaco:
    id: str
    arquivo: str
    documento: str
    secoes: tuple[str, ...]   # seções que o pedaço cobre
    texto: str
    publico: str
    atualizado: str

    @property
    def para_embedding(self) -> str:
        return f"{self.documento} > {self.secoes[0]}\n{self.texto}"

    @property
    def fontes(self) -> list[str]:
        return [f"{self.arquivo}#{s}" for s in self.secoes]


def por_secao(doc: Documento) -> Iterator[Pedaco]:
    for secao, texto in doc.secoes:
        yield Pedaco(f"{doc.arquivo}#{secao}", doc.arquivo,
                     doc.titulo, (secao,), texto, doc.publico,
                     doc.atualizado)


def por_tamanho(doc: Documento, palavras: int = 60,
                sobra: int = 15) -> Iterator[Pedaco]:
    """Janelas de tamanho fixo que ignoram os títulos."""
    marcadas = [(s, p) for s, t in doc.secoes for p in t.split()]
    passo = palavras - sobra
    for n, inicio in enumerate(range(0, len(marcadas), passo)):
        janela = marcadas[inicio:inicio + palavras]
        secoes = tuple(dict.fromkeys(s for s, _ in janela))
        yield Pedaco(f"{doc.arquivo}#p{n}", doc.arquivo,
                     doc.titulo, secoes,
                     " ".join(p for _, p in janela),
                     doc.publico, doc.atualizado)
        if inicio + palavras >= len(marcadas):
            break


def fatiar(documentos: list[Documento],
           estrategia: str = "secao") -> list[Pedaco]:
    fatiador = {"secao": por_secao, "tamanho": por_tamanho}
    return [p for d in documentos
            for p in fatiador[estrategia](d)]


def tokens_estimados(texto: str) -> int:
    """Uns 4 caracteres por token, só para ordem de grandeza."""
    return round(len(re.sub(r"\s+", " ", texto)) / 4)
