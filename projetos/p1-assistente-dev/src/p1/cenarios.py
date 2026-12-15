"""Monta os repositórios de demonstração do Projeto 1.

Cada cenário de dados/branches/ vira um repositório Git com a
main (o aurora-frete 1.5.0 de dados/alvo/) e uma branch com os
commits descritos em branch.yaml. As datas são fixas, então os
hashes dos commits saem iguais em toda máquina.
"""
import os
import shutil
import subprocess
from pathlib import Path

import yaml

DADOS = Path(__file__).resolve().parents[2] / "dados"
DATA = "2026-12-15T09:00:00-03:00"


def nomes() -> list[str]:
    return sorted(p.name for p in (DADOS / "branches").iterdir())


def descricao(cenario: str) -> str:
    b = yaml.safe_load((DADOS / "branches" / cenario / "branch.yaml")
                       .read_text(encoding="utf-8"))
    return b["descricao"].strip()


def _git(repo: Path, autor: str, *args: str) -> None:
    nome, email = autor.rsplit(" <", 1)
    env = {**os.environ, "GIT_AUTHOR_NAME": nome,
           "GIT_AUTHOR_EMAIL": email.rstrip(">"),
           "GIT_COMMITTER_NAME": nome,
           "GIT_COMMITTER_EMAIL": email.rstrip(">"),
           "GIT_AUTHOR_DATE": DATA, "GIT_COMMITTER_DATE": DATA}
    subprocess.run(["git", "-C", str(repo), *args], env=env,
                   check=True, capture_output=True)


def preparar(destino: Path, cenario: str) -> Path:
    pasta = DADOS / "branches" / cenario
    b = yaml.safe_load((pasta / "branch.yaml").read_text("utf-8"))
    repo = destino / cenario
    if repo.exists():
        shutil.rmtree(repo)
    shutil.copytree(DADOS / "alvo", repo)
    (repo / "gitignore").rename(repo / ".gitignore")
    lucas = "Lucas Prado <lucas@aurora.example>"
    _git(repo, lucas, "init", "-q", "-b", "main")
    _git(repo, lucas, "add", ".")
    _git(repo, lucas, "commit", "-q", "-m", "aurora-frete 1.5.0")
    _git(repo, lucas, "checkout", "-q", "-b", b["nome"])
    for c in b["commits"]:
        for arquivo in c["arquivos"]:
            alvo = repo / arquivo
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(pasta / "arquivos" / arquivo, alvo)
            _git(repo, c["autor"], "add", arquivo)
        _git(repo, c["autor"], "commit", "-q", "-m",
             c["mensagem"].strip())
    return repo
