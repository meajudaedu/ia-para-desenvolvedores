"""Segredos só por arquivo, com a regra do capítulo 25.

O serviço se recusa a subir com segredo em variável de ambiente:
ele aparece no `docker inspect` e, cedo ou tarde, num log.
"""
import os
from pathlib import Path


class ConfiguracaoInvalida(SystemExit):
    pass


def segredo(nome: str, amb=os.environ) -> str:
    if nome in amb:
        raise ConfiguracaoInvalida(
            f"{nome} veio em variável de ambiente; "
            f"monte um arquivo e use {nome}_FILE")
    caminho = amb.get(f"{nome}_FILE")
    if not caminho:
        raise ConfiguracaoInvalida(f"defina {nome}_FILE")
    valor = Path(caminho).read_text(encoding="utf-8").strip()
    if not valor:
        raise ConfiguracaoInvalida(f"{caminho} está vazio")
    return valor
