"""Relatório de lacunas para o RH: o que o manual não responde.

uv run python -m p3.lacunas [--banco trabalho/p3.sqlite]

Junta as perguntas que terminaram em "não encontrei" (pela
pergunta usada na busca, já completa) e as respostas que alguém
marcou como não úteis. Pergunta repetida no topo é a próxima
seção que o manual precisa ganhar.
"""
import argparse
from dataclasses import dataclass

from . import banco
from .montagem import BANCO


@dataclass(frozen=True)
class Lacuna:
    pergunta: str
    vezes: int
    situacoes: str


def sem_resposta(con) -> list[Lacuna]:
    linhas = con.execute(
        "SELECT pergunta_usada, COUNT(*),"
        " GROUP_CONCAT(DISTINCT situacao) FROM turnos"
        " WHERE situacao != 'respondida'"
        " GROUP BY lower(pergunta_usada)"
        " ORDER BY COUNT(*) DESC, pergunta_usada").fetchall()
    return [Lacuna(*r) for r in linhas]


def nao_uteis(con) -> list[tuple[str, str]]:
    return [tuple(r) for r in con.execute(
        "SELECT t.pergunta_usada, a.comentario FROM avaliacoes a"
        " JOIN turnos t ON t.id = a.turno WHERE a.util = 0"
        " ORDER BY a.quando")]


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--banco", default=str(BANCO))
    con = banco.abrir(args.parse_args().banco)
    print("Perguntas sem resposta")
    for x in sem_resposta(con):
        print(f"  {x.vezes:3d}x  {x.pergunta}  ({x.situacoes})")
    print("Respostas marcadas como não úteis")
    for pergunta, comentario in nao_uteis(con):
        print(f"  {pergunta}: {comentario or '(sem comentário)'}")


if __name__ == "__main__":
    main()
