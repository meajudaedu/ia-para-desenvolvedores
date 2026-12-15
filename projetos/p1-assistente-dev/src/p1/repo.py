"""O que o revisor precisa saber de uma branch, lido do Git."""
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Commit:
    hash: str
    autor: str
    assunto: str
    agente: str          # trailer "Agente:"; vazio se foi pessoa
    arquivos: tuple[str, ...]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True,
        text=True, check=True).stdout


def branch_atual(repo: Path) -> str:
    return git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip()


def diff(repo: Path, base: str) -> str:
    # três pontos: compara com o ponto em que a branch saiu da base
    return git(repo, "diff", "--unified=3", f"{base}...HEAD")


def commits(repo: Path, base: str) -> list[Commit]:
    formato = ("%h%x1f%an%x1f%s%x1f"
               "%(trailers:key=Agente,valueonly,separator=)%x1e")
    saida = git(repo, "log", f"--format={formato}", f"{base}..HEAD")
    lista = []
    for bloco in saida.split("\x1e"):
        if not bloco.strip("\n"):
            continue
        # strip("\n"): o \x1f conta como espaço para str.strip()
        h, autor, assunto, agente = bloco.strip("\n").split("\x1f")
        arquivos = git(repo, "show", "--name-only", "--format=",
                       h).split()
        lista.append(Commit(h, autor, assunto, agente.strip(),
                            tuple(arquivos)))
    return lista


def conteudo(repo: Path, caminho: str, ref: str = "HEAD") -> str:
    return git(repo, "show", f"{ref}:{caminho}")
