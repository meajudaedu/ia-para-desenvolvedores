"""Fila de tarefas no SQLite, com posse por prazo e repetição.

Pegar uma tarefa é um UPDATE só: marca em andamento e empurra
disponivel_em para o fim do prazo. Se o trabalhador morrer no
meio, a tarefa volta sozinha quando o prazo vence. Por isso a
entrega é "pelo menos uma vez", e cada passo tem de aguentar
ser repetido.
"""
import sqlite3
from dataclasses import dataclass

PRAZO = 60.0          # segundos de posse de uma tarefa
MAX_TENTATIVAS = 5


@dataclass(frozen=True)
class Tarefa:
    id: int
    chamado_id: int
    tentativas: int


def pegar(con: sqlite3.Connection, agora: float,
          prazo: float = PRAZO) -> Tarefa | None:
    with con:
        con.execute(
            "UPDATE tarefas SET situacao = 'morta',"
            " ultimo_erro = 'prazo vencido demais'"
            " WHERE situacao = 'em_andamento'"
            " AND disponivel_em <= ? AND tentativas >= ?",
            (agora, MAX_TENTATIVAS))
        linha = con.execute(
            "UPDATE tarefas SET situacao = 'em_andamento',"
            " tentativas = tentativas + 1, disponivel_em = ?"
            " WHERE id = (SELECT id FROM tarefas"
            "  WHERE situacao IN ('pendente', 'em_andamento')"
            "  AND disponivel_em <= ?"
            "  ORDER BY disponivel_em, id LIMIT 1)"
            " RETURNING id, chamado_id, tentativas",
            (agora + prazo, agora)).fetchone()
    return Tarefa(*linha) if linha else None


def concluir(con: sqlite3.Connection, t: Tarefa) -> None:
    with con:
        con.execute("UPDATE tarefas SET situacao = 'concluida'"
                    " WHERE id = ?", (t.id,))


def espera(tentativas: int) -> float:
    return min(2.0 ** tentativas, 300.0)


def falhar(con: sqlite3.Connection, t: Tarefa, erro: str,
           agora: float, transitorio: bool) -> str:
    morreu = not transitorio or t.tentativas >= MAX_TENTATIVAS
    situacao = "morta" if morreu else "pendente"
    with con:
        con.execute(
            "UPDATE tarefas SET situacao = ?, ultimo_erro = ?,"
            " disponivel_em = ? WHERE id = ?",
            (situacao, erro, agora + espera(t.tentativas), t.id))
    return situacao


def contagem(con: sqlite3.Connection) -> dict[str, int]:
    linhas = con.execute("SELECT situacao, count(*) FROM tarefas"
                         " GROUP BY situacao ORDER BY situacao")
    return {s: n for s, n in linhas}
