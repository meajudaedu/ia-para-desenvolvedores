"""Verificações determinísticas: as que podem bloquear o merge.

Cada regra é objetiva (dá o mesmo resultado toda vez) e vem da
experiência dos capítulos 6 e 20: branch própria, arquivos
protegidos, segredos, tamanho, testes passando e teste existente
alterado por agente.
"""
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .apontamentos import Apontamento
from .diff import ArquivoAlterado
from .repo import Commit

SEGREDOS = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?i:(api[_-]?key|senha|password|secret)\s*[:=]\s*"
    r"['\"][^'\"]{6,}['\"]))")


@dataclass
class Config:
    """Lida de revisor.toml na raiz do repositório revisado."""
    base: str = "main"
    codigo: tuple[str, ...] = ("src/",)
    testes: tuple[str, ...] = ("tests/",)
    protegidos: tuple[str, ...] = ("revisor.toml", ".github/")
    max_linhas: int = 400
    comando_testes: list[str] = field(
        default_factory=lambda: ["python", "-m", "pytest", "-q"])

    @classmethod
    def ler(cls, repo: Path) -> "Config":
        arquivo = repo / "revisor.toml"
        if not arquivo.exists():
            return cls()
        d = tomllib.loads(arquivo.read_text(encoding="utf-8"))
        for chave in ("codigo", "testes", "protegidos"):
            if chave in d:
                d[chave] = tuple(d[chave])
        return cls(**d)


def verificar(repo: Path, branch: str, cfg: Config,
              arquivos: list[ArquivoAlterado],
              commits: list[Commit],
              rodar_testes: bool = True) -> list[Apontamento]:
    achados: list[Apontamento] = []

    def bloqueia(tipo, texto, arquivo="", linha=None):
        achados.append(Apontamento("regra", "bloqueia", tipo,
                                   arquivo, linha, texto))

    if branch == cfg.base:
        bloqueia("branch", f"você está na própria {cfg.base}")
    novas = 0
    for a in arquivos:
        if a.caminho.startswith(cfg.protegidos):
            bloqueia("protegido", "arquivo protegido alterado",
                     a.caminho)
        for n, texto in a.adicionadas.items():
            novas += 1
            if SEGREDOS.search(texto):
                bloqueia("segredo", "possível segredo no "
                         "código; use variável de ambiente "
                         "ou cofre", a.caminho, n)
    if novas > cfg.max_linhas:
        bloqueia("tamanho", f"{novas} linhas novas (limite "
                 f"{cfg.max_linhas}); divida a mudança")
    achados += _testes_alterados_por_agente(arquivos, commits,
                                            cfg)
    if rodar_testes:
        comando = [sys.executable if c == "python" else c
                   for c in cfg.comando_testes]
        r = subprocess.run(comando, cwd=repo, capture_output=True,
                           text=True)
        if r.returncode != 0:
            ultima = (r.stdout.strip().splitlines() or ["?"])[-1]
            bloqueia("testes", f"os testes falharam: {ultima}")
    achados += _codigo_sem_teste(arquivos, cfg)
    return achados


def _testes_alterados_por_agente(arquivos, commits, cfg):
    """Teste que já existia só muda em commit de pessoa
    (capítulo 20)."""
    existentes = {a.caminho for a in arquivos if not a.novo}
    vistos, achados = set(), []
    for c in commits:
        if not c.agente:
            continue
        for caminho in c.arquivos:
            if (caminho.startswith(cfg.testes)
                    and caminho in existentes
                    and caminho not in vistos):
                vistos.add(caminho)
                achados.append(Apontamento(
                    "regra", "bloqueia", "teste-de-agente",
                    caminho, None, f"teste existente alterado pelo agente "
                    f"'{c.agente}' no commit {c.hash}; só uma "
                    "pessoa muda teste que já existia"))
    return achados


def _codigo_sem_teste(arquivos, cfg):
    mudou_teste = any(a.caminho.startswith(cfg.testes)
                      for a in arquivos)
    if mudou_teste:
        return []
    return [Apontamento("regra", "atencao", "sem-teste",
                        a.caminho, None, "código alterado sem "
                        "teste novo ou alterado")
            for a in arquivos
            if a.caminho.startswith(cfg.codigo)
            and a.caminho.endswith(".py") and a.adicionadas]
