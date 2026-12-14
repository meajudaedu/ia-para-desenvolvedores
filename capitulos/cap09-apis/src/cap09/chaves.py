"""Chaves da aplicação: quem pode chamar a API intermediária.

    uv run python -m cap09.chaves nova <empresa> <usuario>

A chave do provedor fica só no servidor. Cada cliente recebe
uma chave da Aurora, e o servidor guarda apenas o hash dela.
"""
import hashlib
import secrets
import sys
from dataclasses import dataclass
from pathlib import Path

ARQUIVO = Path("chaves.txt")


@dataclass(frozen=True)
class Cliente:
    empresa: str
    usuario: str


def resumo(chave: str) -> str:
    return hashlib.sha256(chave.encode()).hexdigest()


class Chaves:
    def __init__(self, arquivo: Path = ARQUIVO) -> None:
        self._arquivo = arquivo
        self._por_hash: dict[str, Cliente] = {}
        if arquivo.exists():
            for linha in arquivo.read_text().splitlines():
                if linha.strip():
                    h, empresa, usuario = linha.split()
                    self._por_hash[h] = Cliente(empresa, usuario)

    def nova(self, empresa: str, usuario: str) -> str:
        chave = "aur_" + secrets.token_urlsafe(32)
        h = resumo(chave)
        self._por_hash[h] = Cliente(empresa, usuario)
        with self._arquivo.open("a") as f:
            f.write(f"{h} {empresa} {usuario}\n")
        return chave   # mostrada uma vez; não fica gravada

    def identificar(self, chave: str) -> Cliente | None:
        return self._por_hash.get(resumo(chave))


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "nova":
        sys.exit("uso: python -m cap09.chaves nova "
                 "EMPRESA USUARIO")
    print(Chaves().nova(sys.argv[2], sys.argv[3]))
