"""A fila do atendente: nada chega ao cliente sem passar por aqui.

    uv run python -m p4.atendente                    # fila
    uv run python -m p4.atendente portal:P-2001 --por diego
    uv run python -m p4.atendente email:<id> --por diego \\
        --texto "resposta corrigida"
    uv run python -m p4.atendente portal:P-2005 --por diego \\
        --recusar "cliente ligou e resolvemos por telefone"

Aprovar é um UPDATE condicional e um INSERT na mesma transação:
dois cliques não geram dois envios, e um envio sem aprovação
esbarra no gatilho do banco.
"""
import argparse
import json
import os
import re
import sqlite3
import time
from pathlib import Path

import yaml

from .banco import abrir, evento

DADOS = Path(__file__).resolve().parents[2] / "dados"
QUEM_RESPONDE = {"atendente", "supervisora"}


class SemPermissao(Exception):
    pass


class JaDecidido(Exception):
    pass


def papel(login: str) -> str | None:
    pessoas = yaml.safe_load((DADOS / "atendentes.yaml")
                             .read_text(encoding="utf-8"))
    return pessoas.get(login)


def fila(con: sqlite3.Connection) -> list[sqlite3.Row]:
    """Tudo o que espera uma pessoa, inclusive tarefa que morreu."""
    return con.execute(
        "SELECT c.origem || ':' || c.id_externo AS referencia,"
        " CASE WHEN t.destino = 'automatico' THEN t.fila END"
        " AS fila, t.prioridade, r.situacao, r.texto AS rascunho,"
        " r.alertas, c.texto, k.situacao AS tarefa"
        " FROM chamados c JOIN tarefas k ON k.chamado_id = c.id"
        " LEFT JOIN triagens t"
        "   ON t.referencia = c.origem || ':' || c.id_externo"
        " LEFT JOIN rascunhos r"
        "   ON r.referencia = c.origem || ':' || c.id_externo"
        " WHERE coalesce(r.decisao, 'pendente') = 'pendente'"
        "   AND (r.referencia IS NOT NULL OR k.situacao = 'morta')"
        " ORDER BY t.prioridade = 'alta' DESC, c.id").fetchall()


def _decidir(con, ref: str, por: str, decisao: str,
             agora: float) -> sqlite3.Row:
    if papel(por) not in QUEM_RESPONDE:
        raise SemPermissao(f"{por} não responde a clientes")
    linha = con.execute(
        "UPDATE rascunhos SET decisao = ?, decidido_por = ?,"
        " decidido_em = ? WHERE referencia = ?"
        " AND decisao = 'pendente' RETURNING texto",
        (decisao, por, agora, ref)).fetchone()
    if linha is None:
        raise JaDecidido(f"{ref} não está pendente")
    return linha


def sem_citacoes(texto: str) -> str:
    """As citações são para o atendente conferir, não para o cliente."""
    return re.sub(r"\s*\[\d+\]", "", texto)


def aprovar(con: sqlite3.Connection, ref: str, por: str,
            agora: float, texto: str | None = None) -> str:
    """Põe a resposta na caixa de saída e devolve o texto."""
    with con:
        sugerido = _decidir(con, ref, por, "aprovado", agora)
        final = texto or sem_citacoes(sugerido["texto"] or "")
        if not final:
            raise ValueError(f"{ref} não tem rascunho: "
                             "escreva a resposta com --texto")
        con.execute("INSERT INTO envios (referencia, texto,"
                    " aprovado_por, em) VALUES (?, ?, ?, ?)",
                    (ref, final, por, agora))
        nome = ("editou" if texto and sugerido["texto"]
                else "aprovou")
        evento(con, ref, nome, por, agora)
    return final


def recusar(con: sqlite3.Connection, ref: str, por: str,
            motivo: str, agora: float) -> None:
    with con:
        _decidir(con, ref, por, "recusado", agora)
        evento(con, ref, f"recusou: {motivo}", por, agora)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("referencia", nargs="?")
    p.add_argument("--por")
    p.add_argument("--texto")
    p.add_argument("--recusar", metavar="MOTIVO")
    args = p.parse_args()
    con = abrir(os.environ.get("AURORA_P4_BANCO",
                               "trabalho/central.sqlite"))
    if args.referencia is None:
        for r in fila(con):
            alertas = len(json.loads(r["alertas"] or "[]"))
            print(f"{r['referencia'][:22]:<22} {r['fila'] or '?':<10}"
                  f" {r['prioridade'] or '-':<5}"
                  f" {r['situacao'] or 'tarefa ' + r['tarefa']:<9}"
                  f" alertas {alertas}")
        return
    if not args.por:
        p.error("informe --por")
    if args.recusar:
        try:
            recusar(con, args.referencia, args.por, args.recusar,
                    time.time())
        except (JaDecidido, SemPermissao) as e:
            raise SystemExit(f"nada feito: {e}")
        print(f"{args.referencia} recusado por {args.por}")
        return
    try:
        final = aprovar(con, args.referencia, args.por,
                        time.time(), args.texto)
    except (JaDecidido, SemPermissao, ValueError) as e:
        raise SystemExit(f"nada feito: {e}")
    print(f"{args.referencia} -> caixa de saída ({args.por}):")
    print(final)


if __name__ == "__main__":
    main()
