"""Carrega o ERP fictício da Aurora num banco SQLite, para os laboratórios iniciais."""
import os
import sqlite3
from pathlib import Path

PASTA_DADOS = Path(os.environ.get("AURORA_DADOS", Path(__file__).resolve().parents[4] / "aurora" / "dados"))


def banco_aurora(caminho: str | Path = ":memory:") -> sqlite3.Connection:
    """Cria o banco com o esquema e os dados da Aurora e devolve a conexão."""
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    for arquivo in sorted(PASTA_DADOS.glob("*.sql")):
        conexao.executescript(arquivo.read_text(encoding="utf-8"))
    return conexao
