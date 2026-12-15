"""Uso: python -m cap17.atender --chamado email

Sem AURORA_PROVEDOR (ou com "simulado"), usa os roteiros
escritos à mão; com um provedor real, aceita --texto.
"""
import argparse
import os
import textwrap
from pathlib import Path

from aurora_ia import criar_provedor

from .agente import Limites, Rastro, atender
from .ferramentas import bancada_padrao
from .roteiros import CHAMADOS, provedor_de_roteiro


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--chamado", choices=sorted(CHAMADOS))
    p.add_argument("--texto")
    p.add_argument("--sem-compactar", action="store_true")
    p.add_argument("--rastro", type=Path,
                   default=Path("rastros"))
    a = p.parse_args()
    real = os.environ.get("AURORA_PROVEDOR",
                          "simulado") != "simulado"
    if real and not (a.texto or a.chamado):
        p.error("informe --texto ou --chamado")
    if real:
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
        texto = a.texto or CHAMADOS[a.chamado]
    elif a.chamado:
        provedor = provedor_de_roteiro(a.chamado)
        modelo = "roteiro-escrito-a-mao"
        texto = CHAMADOS[a.chamado]
    else:
        p.error("sem provedor real, use --chamado")
    nome = a.chamado or "livre"
    limites = Limites(manter_resultados=None
                      if a.sem_compactar else 2)
    at = atender(texto, provedor, modelo, bancada_padrao(),
                 limites, Rastro(a.rastro / f"{nome}.jsonl"))
    for c in at.chamadas:
        print(textwrap.shorten(f"-> {c.nome} {c.argumentos}", 66,
                               placeholder=" ...}"))
    print(f"[parada: {at.parada}]")
    print(f"[passos: {at.passos}; tokens: {at.tokens}]")
    if at.final:
        fontes = ", ".join(at.final.fontes)
        rotulo = (f"PROPOSTA (fontes: {fontes})"
                  if at.final.tipo == "resposta"
                  else f"ESCALADO {at.final.severidade}")
        print(rotulo)
        print(textwrap.fill(at.final.texto, 66))
    else:
        print("Sem conclusão: o chamado volta para a fila com"
              " o rastro.")


if __name__ == "__main__":
    principal()
