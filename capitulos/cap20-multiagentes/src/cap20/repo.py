"""Operações Git e testes do repositório em que a equipe trabalha.

Só o coordenador chama estas funções. Os agentes não rodam Git:
eles escrevem arquivos na área do papel deles, e o coordenador
confere, faz o commit no ramo da demanda e roda os testes. Nada
aqui faz merge, push ou deploy.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MODELO = Path(__file__).parent / "projeto"
AUTOR = ["-c", "user.name=Equipe de agentes",
         "-c", "user.email=equipe@aurora.local"]


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", *AUTOR, *args], cwd=repo,
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


def preparar(destino: Path) -> Path:
    """Cria o repositório aurora-frete com o histórico inicial."""
    repo = (destino / "aurora-frete").resolve()
    if repo.exists():
        shutil.rmtree(repo)
    shutil.copytree(MODELO, repo,
                    ignore=shutil.ignore_patterns("__pycache__"))
    (repo / "gitignore").rename(repo / ".gitignore")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "aurora-frete 1.4.0")
    return repo


def criar_ramo(repo: Path, nome: str) -> str:
    """Cria o ramo a partir de main e devolve o commit de main."""
    git(repo, "switch", "-q", "-c", nome, "main")
    return git(repo, "rev-parse", "--short", "main")


def alterados(repo: Path) -> list[str]:
    saida = git(repo, "status", "--porcelain",
                "--untracked-files=all")
    return [linha[3:] for linha in saida.splitlines()]


def commitar(repo: Path, resumo: str, demanda: str,
             agente: str, rodada: int) -> str | None:
    """Commit do que o agente escreveu, com o papel no trailer."""
    if not alterados(repo):
        return None
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", resumo,
        "--trailer", f"Demanda: {demanda}",
        "--trailer", f"Agente: {agente}",
        "--trailer", f"Rodada: {rodada}")
    return git(repo, "rev-parse", "--short", "HEAD")


def arquivos_do_ramo(repo: Path) -> list[str]:
    return git(repo, "diff", "--name-only",
               "main...HEAD").splitlines()


def diff_do_ramo(repo: Path) -> str:
    return git(repo, "diff", "main...HEAD")


def rodar_testes(repo: Path, tempo: int = 60
                 ) -> tuple[bool, str]:
    """Roda a suíte inteira num processo separado, com prazo."""
    ambiente = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-rf",
             "-p", "no:cacheprovider", "--tb=line"],
            cwd=repo, capture_output=True, text=True,
            timeout=tempo, env=ambiente)
    except subprocess.TimeoutExpired:
        return False, f"testes passaram de {tempo} s"
    linhas = r.stdout.strip().splitlines() or ["sem saída"]
    falhas = [l.removeprefix(f"{repo}/") for l in linhas
              if l.startswith((str(repo), "FAILED"))]
    total = re.sub(r" in [\d.]+s.*", "", linhas[-1])
    return r.returncode == 0, "\n".join(falhas + [total])
