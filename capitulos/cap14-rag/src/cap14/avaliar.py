"""Avalia recuperação e a decisão de responder ou não.

Mede só o que acontece antes do modelo de linguagem: se a fonte
certa foi recuperada e se o limiar deixa passar o que deve.

uv run python -m cap14.avaliar [--fatiamento tamanho]
"""
import argparse
from pathlib import Path

import yaml
from cap13.embeddings import criar_embedder
from cap13.montagem import criar_reranker

from .base import BaseMemoria
from .ingestao import carregar, fatiar
from .recuperacao import Recuperador

DADOS = Path(__file__).resolve().parents[2] / "dados"


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--fatiamento", default="secao",
                      choices=["secao", "tamanho"])
    args.add_argument("--detalhes", action="store_true")
    opcoes = args.parse_args()
    perguntas = yaml.safe_load(
        (DADOS / "perguntas.yaml").read_text(encoding="utf-8"))
    embedder = criar_embedder()
    pedacos = fatiar(carregar(), opcoes.fatiamento)
    base = BaseMemoria()
    base.atualizar(pedacos, embedder)
    rec = Recuperador(base, embedder, criar_reranker())
    print(f"{len(pedacos)} pedaços ({opcoes.fatiamento}); "
          f"reranker: {'sim' if rec.reranker else 'não'}")
    respondiveis, acertos, primeiro, notas = 0, 0, 0, []
    for p in perguntas:
        achados = rec.buscar(p["pergunta"], p["perfil"], 4)
        fontes = [f for a in achados for f in a.pedaco.fontes]
        topo = max((a.nota for a in achados), default=0.0)
        notas.append((p["tipo"], topo))
        if p["tipo"] == "respondivel":
            respondiveis += 1
            esperados = set(p["esperados"])
            acertos += bool(esperados & set(fontes))
            primeiro += bool(achados and esperados
                             & set(achados[0].pedaco.fontes))
        if opcoes.detalhes:
            print(f"  {topo:6.3f} {p['tipo']:11} {p['pergunta']}")
    print(f"fonte certa em 1º: {primeiro}/{respondiveis}; "
          f"entre as 4: {acertos}/{respondiveis}")
    print("limiar  respondíveis bloqueadas  "
          "fora/restritas respondidas")
    total_fora = sum(t != "respondivel" for t, _ in notas)
    for limiar in sorted({0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3,
                          0.4, 0.45, 0.5, 0.55, 0.6}):
        bloqueadas = sum(t == "respondivel" and n < limiar
                         for t, n in notas)
        passaram = sum(t != "respondivel" and n >= limiar
                       for t, n in notas)
        print(f"{limiar:6.2f}  {bloqueadas:3d} de "
              f"{respondiveis:<16d}  {passaram:3d} de {total_fora}")


if __name__ == "__main__":
    main()
