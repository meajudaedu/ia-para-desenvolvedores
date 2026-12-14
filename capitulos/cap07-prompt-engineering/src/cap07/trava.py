"""Trava de versões: o hash de cada prompt publicado.

    uv run python -m cap07.trava            confere
    uv run python -m cap07.trava --incluir  registra versões novas

A trava só aceita versões novas. Se um arquivo já registrado
mudou, ela recusa e pede uma versão nova.
"""
import hashlib
import sys
from pathlib import Path

from .biblioteca import PASTA

ARQUIVO = "versoes.lock"


def calcular(pasta: Path = PASTA) -> dict[str, str]:
    return {
        a.relative_to(pasta).as_posix():
            hashlib.sha256(a.read_bytes()).hexdigest()
        for a in sorted(pasta.glob("*/v*.yaml"))}


def ler(pasta: Path = PASTA) -> dict[str, str]:
    trava = pasta / ARQUIVO
    if not trava.exists():
        return {}
    linhas = trava.read_text(encoding="utf-8").splitlines()
    pares = (x.split() for x in linhas if x.strip())
    return {caminho: sha for caminho, sha in pares}


def conferir(pasta: Path = PASTA) -> list[str]:
    """Devolve os problemas; lista vazia quer dizer tudo certo."""
    atual, travado = calcular(pasta), ler(pasta)
    problemas = []
    for caminho, sha in travado.items():
        if caminho not in atual:
            problemas.append(f"{caminho}: versão publicada sumiu")
        elif atual[caminho] != sha:
            problemas.append(
                f"{caminho}: editado depois de publicado")
    for caminho in atual.keys() - travado.keys():
        problemas.append(f"{caminho}: versão nova fora da trava")
    return sorted(problemas)


def incluir(pasta: Path = PASTA) -> list[str]:
    atual, travado = calcular(pasta), ler(pasta)
    for caminho, sha in travado.items():
        if atual.get(caminho) != sha:
            raise SystemExit(f"recusado: {caminho} mudou")
    novas = sorted(atual.keys() - travado.keys())
    linhas = [f"{c} {s}" for c, s in sorted(atual.items())]
    (pasta / ARQUIVO).write_text("\n".join(linhas) + "\n",
                                 encoding="utf-8")
    return novas


if __name__ == "__main__":
    if "--incluir" in sys.argv:
        for caminho in incluir():
            print("incluída:", caminho)
    else:
        problemas = conferir()
        print("\n".join(problemas) or "trava em dia")
        if problemas:
            sys.exit("versão publicada não se edita: crie a "
                     "seguinte e rode --incluir")
