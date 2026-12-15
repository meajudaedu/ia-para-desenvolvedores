"""Um passo do workflow: triar um chamado e mandá-lo adiante.

A ordem importa. Primeiro o efeito externo (encaminhar ou abrir
revisão), depois a tarefa concluída. Se o processo cair entre os
dois, a tarefa volta e o passo se repete; a chave de
idempotência impede o chamado de chegar duas vezes à central.
"""
import sqlite3
import time

from aurora_ia import ErroTransitorio

from .banco import referencia
from .classificador import Cascata, Decisao
from .fila import Tarefa, concluir, falhar
from .regras import prioridade


def registrar(con: sqlite3.Connection, ref: str, d: Decisao,
              prio: str, agora: float) -> None:
    destino = "automatico" if d.automatico else "revisao"
    with con:
        con.execute(
            "INSERT OR REPLACE INTO triagens (referencia, fila,"
            " prioridade, confianca, origem, destino, em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ref, d.fila, prio, d.confianca, d.origem, destino,
             agora))


def abrir_revisao(con: sqlite3.Connection, ref: str, texto: str,
                  sugestao: str | None, prio: str) -> None:
    with con:
        con.execute(
            "INSERT INTO revisoes (referencia, texto, sugestao,"
            " prioridade) VALUES (?, ?, ?, ?)"
            " ON CONFLICT (referencia) DO NOTHING",
            (ref, texto, sugestao, prio))


def processar(con: sqlite3.Connection, t: Tarefa,
              cascata: Cascata, central,
              agora: float | None = None) -> str:
    agora = time.time() if agora is None else agora
    c = con.execute("SELECT origem, id_externo, texto"
                    " FROM chamados WHERE id = ?",
                    (t.chamado_id,)).fetchone()
    ref = referencia(c["origem"], c["id_externo"])
    try:
        d = cascata.decidir(c["texto"])
        prio = prioridade(c["texto"])
        registrar(con, ref, d, prio, agora)
        if d.automatico:
            central.encaminhar(ref, d.fila, prio, agora)
        else:
            abrir_revisao(con, ref, c["texto"], d.fila, prio)
    except ErroTransitorio as e:
        return falhar(con, t, str(e), agora, transitorio=True)
    except Exception as e:
        erro = f"{type(e).__name__}: {e}"
        return falhar(con, t, erro, agora, transitorio=False)
    concluir(con, t)
    return "automatico" if d.automatico else "revisao"
