"""Processa uma pasta de e-mails e mostra o destino de cada um.

    uv run python -m cap10.extrair dados/emails
    uv run python -m cap10.extrair dados/emails --mostrar 01

Sem AURORA_PROVEDOR (ou com "simulado"), usa as respostas
gravadas. Com um provedor real, informe o modelo em AURORA_MODELO.
"""
import argparse
import os
import textwrap
from pathlib import Path

import yaml
from aurora_ia import banco_aurora, criar_provedor

from .extrator import PROMPT, processar
from .fila import FilaDeRevisao
from .gravacoes import provedor_gravado

DADOS = Path(__file__).resolve().parents[2] / "dados"


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("pasta", type=Path)
    args.add_argument("--mostrar")
    a = args.parse_args()
    if os.environ.get("AURORA_PROVEDOR",
                      "simulado") != "simulado":
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
    else:
        provedor, modelo = provedor_gravado(PROMPT), "gravado"
    erp = banco_aurora()
    remetentes = yaml.safe_load(
        (DADOS / "remetentes.yaml").read_text())
    fila = FilaDeRevisao()
    for arquivo in sorted(a.pasta.glob("*.eml")):
        r = processar(arquivo.read_text(encoding="utf-8"),
                      provedor, modelo, erp, remetentes)
        print(f"{arquivo.stem:26} {r.destino:10}"
              f" chamadas={r.chamadas}")
        for motivo in r.motivos:
            print(textwrap.fill(motivo.splitlines()[0], 66,
                                initial_indent="  - ",
                                subsequent_indent="    "))
        if r.destino == "revisao":
            fila.incluir(arquivo.name, r)
        if a.mostrar and arquivo.stem.startswith(a.mostrar):
            print(r.pedido.model_dump_json(indent=2)
                  if r.pedido else r.extraido)
    print(f"\nna fila de revisão: {len(fila.pendentes())}")


if __name__ == "__main__":
    main()
