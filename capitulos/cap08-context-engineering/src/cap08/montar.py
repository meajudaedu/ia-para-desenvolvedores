"""Mostra o que entra no contexto para uma pergunta.

    uv run python -m cap08.montar "pergunta" --janela 2000
    uv run python -m cap08.montar "pergunta" --mostrar
    AURORA_PROVEDOR=anthropic uv run python -m cap08.montar \\
        "pergunta" --janela 200000 --perguntar <modelo>
"""
import argparse
import sys
from pathlib import Path

import yaml
from aurora_ia import criar_provedor

from .contagem import ContadorAproximado
from .documentos import PASTA, Buscador, carregar_trechos
from .historico import Turno
from .assistente import responder
from .montador import Contexto, MontadorDeContexto
from .montador import OrcamentoEstourado

CONVERSA = Path(__file__).resolve().parents[2] / "dados"


def exemplo() -> dict:
    arquivo = CONVERSA / "conversa.yaml"
    d = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    d["historico"] = [Turno(**t) for t in d["historico"]]
    d["regras"] = (PASTA / "regras-do-projeto.md").read_text(
        encoding="utf-8")
    return d


def imprimir(ctx: Contexto) -> None:
    print(f"{'bloco':<48}{'tokens':>6}  situação")
    for linha in ctx.relatorio:
        print(f"{linha.bloco[:47]:<48}{linha.tokens:>6}  "
              f"{linha.situacao}")
    print(f"{'total (de ' + str(ctx.orcamento) + ')':<48}"
          f"{ctx.usados:>6}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pergunta")
    ap.add_argument("--janela", type=int, default=2000)
    ap.add_argument("--saida", type=int, default=500)
    ap.add_argument("--mostrar", action="store_true")
    ap.add_argument("--perguntar", metavar="MODELO")
    a = ap.parse_args()
    d = exemplo()
    montador = MontadorDeContexto(ContadorAproximado(),
                                  a.janela, a.saida)
    partes = dict(regras=d["regras"],
                  buscador=Buscador(carregar_trechos()),
                  historico=d["historico"], estado=d["estado"],
                  memoria=d["memoria"])
    try:
        ctx = montador.montar(a.pergunta, **partes)
    except OrcamentoEstourado as erro:
        sys.exit(f"não dá para montar: {erro}")
    if a.perguntar:
        resposta, ctx = responder(criar_provedor(),
                                  a.perguntar, montador,
                                  a.pergunta, **partes)
        imprimir(ctx)
        print("\n" + resposta.texto)
    elif a.mostrar:
        for m in ctx.mensagens:
            print(f"### {m.papel}\n{m.conteudo}\n")
    else:
        imprimir(ctx)


if __name__ == "__main__":
    main()
