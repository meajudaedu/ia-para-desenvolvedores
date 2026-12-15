"""Configuração em produção: segredos só por arquivo.

O Compose monta cada segredo em /run/secrets/<nome> e o serviço
recebe o caminho em NOME_FILE. Uma senha em variável de ambiente
aparece no `docker inspect`, nos processos filhos e, cedo ou
tarde, num log; por isso o serviço se recusa a subir com ela.
"""
import os
from pathlib import Path
from urllib.parse import quote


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


def url_do_banco(amb=os.environ) -> str:
    senha = quote(segredo("BANCO_SENHA", amb), safe="")
    return (f"postgresql://{amb['BANCO_USUARIO']}:{senha}"
            f"@{amb['BANCO_HOST']}:5432/{amb['BANCO_NOME']}")
