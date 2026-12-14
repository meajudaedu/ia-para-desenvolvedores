"""Confere o trabalho de um agente de programação antes de alguém revisar o merge.

    uv run python ferramentas/verificar_branch.py main

Compara a branch atual com a base e reprova se: os testes falham; um arquivo protegido
mudou; aparece algo com cara de segredo no diff; ou a mudança é grande demais para revisar.
Não substitui a revisão humana: só impede que lixo chegue até ela.
"""

import re
import subprocess
import sys

PROTEGIDOS = (
    "src/aurora_precos/tabela_oficial.py",
    "AGENTS.md",
    "ferramentas/",
)
SEGREDOS = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?i:(api[_-]?key|senha|password|secret)\s*[:=]\s*['\"][^'\"]{6,}['\"]))"
)
MAX_LINHAS = 400
COMANDO_TESTES = ["uv", "run", "pytest", "-q"]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True
    ).stdout


def verificar(base: str, rodar_testes: bool = True) -> list[str]:
    problemas = []
    if git("rev-parse", "--abbrev-ref", "HEAD").strip() == base:
        problemas.append(f"você está na própria {base}; "
                         "o agente deve trabalhar numa branch")
    # três pontos: compara com o ponto em que a branch saiu
    intervalo = f"{base}...HEAD"
    arquivos = git("diff", "--name-only", intervalo).splitlines()
    for a in arquivos:
        if a.startswith(PROTEGIDOS):
            problemas.append(f"arquivo protegido alterado: {a}")
    adicionadas = [l[1:] for l in git("diff", intervalo).splitlines()
                   if l.startswith("+") and not l.startswith("+++")]
    for linha in adicionadas:
        if SEGREDOS.search(linha):
            problemas.append("possível segredo no diff: "
                             + linha.strip()[:60])
    if len(adicionadas) > MAX_LINHAS:
        problemas.append(f"diff com {len(adicionadas)} linhas novas "
                         f"(limite {MAX_LINHAS}); divida a tarefa")
    testes = subprocess.run(COMANDO_TESTES) if rodar_testes else None
    if testes is not None and testes.returncode != 0:
        problemas.append("os testes falharam")
    return problemas


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "main"
    problemas = verificar(base)
    for p in problemas:
        print("REPROVADO:", p)
    print(
        "Pronto para revisão humana."
        if not problemas
        else f"{len(problemas)} problema(s)."
    )
    sys.exit(1 if problemas else 0)
