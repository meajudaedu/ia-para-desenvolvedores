"""Fila de revisão humana.

    uv run python -m cap16.revisar
    uv run python -m cap16.revisar portal:P-1042 \\
        --fila fiscal --por lucas
"""
import argparse
import sqlite3
import time

from .banco import abrir
from .central import CentralLocal
from .regras import FILAS


class JaDecidida(Exception):
    pass


def abertas(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute(
        "SELECT referencia, sugestao, prioridade, texto"
        " FROM revisoes WHERE situacao = 'aberta'"
        " ORDER BY prioridade = 'alta' DESC, referencia"
    ).fetchall()


def decidir(con: sqlite3.Connection, central, ref: str,
            fila: str, por: str, agora: float) -> None:
    if fila not in FILAS:
        raise ValueError(f"fila desconhecida: {fila}")
    with con:
        cur = con.execute(
            "UPDATE revisoes SET situacao = 'decidida', fila = ?,"
            " decidido_por = ?, decidido_em = ?"
            " WHERE referencia = ? AND situacao = 'aberta'"
            " RETURNING prioridade", (fila, por, agora, ref))
        linha = cur.fetchone()
    if linha is None:
        raise JaDecidida(f"{ref} não está aberta")
    try:
        central.encaminhar(ref, fila, linha["prioridade"], agora)
    except Exception:
        with con:     # devolve a revisão para quem tentar de novo
            con.execute(
                "UPDATE revisoes SET situacao = 'aberta',"
                " fila = NULL, decidido_por = NULL,"
                " decidido_em = NULL WHERE referencia = ?",
                (ref,))
        raise


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("referencia", nargs="?")
    p.add_argument("--fila", choices=FILAS)
    p.add_argument("--por")
    args = p.parse_args()
    con = abrir()
    if args.referencia is None:
        for r in abertas(con):
            texto = r["texto"][:34]
            print(f"{r['referencia']:<14} {r['prioridade']:<5}"
                  f" {r['sugestao'] or '-':<10} {texto}")
        return
    if not (args.fila and args.por):
        p.error("informe --fila e --por")
    try:
        decidir(con, CentralLocal(con), args.referencia,
                args.fila, args.por, time.time())
    except JaDecidida as e:
        raise SystemExit(f"nada feito: {e}")
    print(f"{args.referencia} -> {args.fila} ({args.por})")


if __name__ == "__main__":
    main()
