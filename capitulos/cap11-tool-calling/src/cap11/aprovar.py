"""Fila de aprovação.

  python -m cap11.aprovar                     lista pendentes
  python -m cap11.aprovar 1 --por helena      aprova
  python -m cap11.aprovar 1 --por helena --recusar "motivo"
"""
import argparse
import json

from . import aprovacoes
from .banco import abrir
from .ferramentas import SemPermissao


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("numero", type=int, nargs="?")
    p.add_argument("--por")
    p.add_argument("--recusar", metavar="MOTIVO")
    a = p.parse_args()
    erp = abrir()
    if a.numero is None:
        for linha in aprovacoes.pendentes(erp):
            args = json.loads(linha["argumentos"])
            itens = ", ".join(f"{i['quantidade']} x {i['sku']}"
                              for i in args["itens"])
            print(f"nº {linha['id']} de {linha['pedido_por']}: "
                  f"cliente {args['cliente_id']}, {itens}")
        return
    try:
        if a.recusar:
            aprovacoes.recusar(erp, a.numero, a.por, a.recusar)
            print(f"aprovação {a.numero} recusada")
        else:
            pedido = aprovacoes.aprovar(erp, a.numero, a.por)
            print(f"aprovação {a.numero}: pedido {pedido} criado")
    except SemPermissao as e:
        raise SystemExit(f"recusado: {e}")


if __name__ == "__main__":
    principal()
