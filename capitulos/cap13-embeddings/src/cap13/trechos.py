"""Corta a documentação da Aurora em trechos, um por seção.

Cada seção `##` de um arquivo Markdown vira um trecho. O texto que
vai para o modelo de embeddings leva o título do documento e o da
seção, porque uma seção como "Rollback" sozinha diz pouco.
"""
import hashlib
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
PASTA = RAIZ / "aurora" / "documentos"
FORA = {"README.md", "regras-do-projeto.md"}
SUBPASTAS = ("tecnica",)


@dataclass(frozen=True)
class Trecho:
    id: str          # arquivo#seção, como no capítulo 8
    documento: str   # título do arquivo (linha "# ...")
    secao: str
    texto: str

    @property
    def para_embedding(self) -> str:
        return f"{self.documento} > {self.secao}\n{self.texto}"

    @property
    def hash(self) -> str:
        return hashlib.sha256(
            self.para_embedding.encode()).hexdigest()


def arquivos(pasta: Path = PASTA) -> list[Path]:
    lista = [a for a in pasta.glob("*.md") if a.name not in FORA]
    for sub in SUBPASTAS:
        lista += (pasta / sub).glob("*.md")
    return sorted(lista)


def do_markdown(nome: str, texto: str) -> list[Trecho]:
    cabeca, *secoes = texto.split("\n## ")
    documento = cabeca.removeprefix("# ").splitlines()[0]
    trechos = []
    for bloco in secoes:
        titulo, _, corpo = bloco.partition("\n")
        trechos.append(Trecho(f"{nome}#{titulo.strip()}",
                              documento, titulo.strip(),
                              corpo.strip()))
    return trechos


def carregar(pasta: Path = PASTA) -> list[Trecho]:
    trechos = []
    for arquivo in arquivos(pasta):
        nome = arquivo.relative_to(pasta).as_posix()
        trechos += do_markdown(
            nome, arquivo.read_text(encoding="utf-8"))
    return trechos
