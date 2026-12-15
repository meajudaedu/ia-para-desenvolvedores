"""Várias empresas na mesma instalação.

Cada empresa tem a sua configuração, a sua pilha de provedores,
o seu cache e as suas linhas na auditoria. Nada é compartilhado
entre empresas sem passar pelo Contexto.
"""
import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

DADOS = Path(__file__).resolve().parents[2] / "dados"
NA_NUVEM = frozenset({"openai", "anthropic"})


class ConfiguracaoInvalida(Exception):
    pass


@dataclass(frozen=True)
class Contexto:
    """Quem está pedindo. Vem da autenticação, nunca do corpo."""

    empresa: str
    usuario: str


@dataclass(frozen=True)
class Empresa:
    id: str
    nome: str
    dados_podem_sair: bool
    cache_horas: float
    rotas: tuple[dict, ...]

    def conferir(self) -> None:
        if self.dados_podem_sair:
            return
        fora = [r["nome"] for r in self.rotas
                if r["formato"] in NA_NUVEM]
        if fora:
            raise ConfiguracaoInvalida(
                f"{self.id}: dados não podem sair, mas a "
                f"configuração tem as rotas {fora}")


def carregar(arquivo: Path = DADOS / "empresas.yaml"
             ) -> dict[str, Empresa]:
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    empresas = {}
    for id_, e in dados.items():
        emp = Empresa(id_, e["nome"], e["dados_podem_sair"],
                      e["cache_horas"], tuple(e["rotas"]))
        emp.conferir()
        empresas[id_] = emp
    return empresas


class Auditoria:
    """Quem pediu o quê, a quem e com que resultado.

    Guarda o hash do conteúdo, não o conteúdo: o e-mail do
    cliente não precisa morar em mais um lugar.
    """

    def __init__(self, caminho: str = ":memory:") -> None:
        self.db = sqlite3.connect(caminho)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS auditoria (momento TEXT,"
            " empresa TEXT, usuario TEXT, operacao TEXT,"
            " origem TEXT, modelo TEXT, entrada INTEGER,"
            " saida INTEGER, conteudo_sha TEXT, desfecho TEXT)")

    def registrar(self, ctx: Contexto, operacao: str,
                  origem: str, modelo: str, entrada: int,
                  saida: int, conteudo: str, desfecho: str
                  ) -> None:
        sha = hashlib.sha256(conteudo.encode()).hexdigest()
        with self.db:
            self.db.execute(
                "INSERT INTO auditoria VALUES"
                " (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (datetime.now(UTC).isoformat(), ctx.empresa,
                 ctx.usuario, operacao, origem, modelo, entrada,
                 saida, sha[:16], desfecho))

    def consultar(self, ctx: Contexto) -> list[tuple]:
        """A única leitura: sempre filtrada pela empresa."""
        return self.db.execute(
            "SELECT usuario, operacao, origem, modelo, entrada,"
            " saida, conteudo_sha, desfecho FROM auditoria"
            " WHERE empresa = ? ORDER BY rowid",
            (ctx.empresa,)).fetchall()
