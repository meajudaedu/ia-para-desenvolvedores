"""Quem usa o assistente e o que pode ver (dados fictícios)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Usuario:
    login: str
    papel: str            # vendedor ou gerente
    vendedor: str | None  # nome no cadastro de clientes


USUARIOS = {
    "marina": Usuario("marina", "vendedor", "Marina"),
    "rafael": Usuario("rafael", "vendedor", "Rafael"),
    "tiago": Usuario("tiago", "vendedor", "Tiago"),
    "helena": Usuario("helena", "gerente", None),
}
