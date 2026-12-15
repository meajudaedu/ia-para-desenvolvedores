"""O portão de cada versão: o do capítulo 22, empresa por empresa.

    uv run python -m p6.portao --versao 2           # compara
    uv run python -m p6.portao --versao 1 --aprovar  # grava bases

Roda o conjunto dourado de cada empresa com a versão candidata do
prompt e compara com a base aprovada em bases/<empresa>.json,
com portao.comparar do cap22 sem mudar uma linha. Uma regressão
em qualquer empresa fecha o portão para todas: a imagem é uma só.
"""
import argparse
import json
import sys
from pathlib import Path

from cap22 import portao, suite
from cap22.rastreio import (ProvedorRastreado, RecuperadorRastreado,
                            configurar)

from .inquilinos import carregar
from .respostas import (Medidor, criar_assistente,
                        criar_provedor_da_empresa, criar_recuperador,
                        itens)

BASES = Path(__file__).resolve().parents[2] / "bases"
# Com o provedor gravado, a latência é de milissegundos e oscila
# com a máquina; abaixo deste piso, a mudança de p95 vira
# observação, não regressão.
PISO_LATENCIA_MS = 100


def avaliar(versao: int) -> dict[str, dict]:
    resumos = {}
    for id_, inq in carregar().items():
        tracer, memoria = configurar()
        rec = RecuperadorRastreado(criar_recuperador(inq), tracer)
        prov = ProvedorRastreado(Medidor(criar_provedor_da_empresa(
            inq, versao)), tracer, "gravado")
        a = criar_assistente(inq, versao, rec, prov)
        linhas = suite.rodar(itens(inq), a, tracer, memoria)
        resumos[id_] = suite.resumo(linhas, a.prompt, a.limiar,
                                    rec.interno.reranker is not None)
    return resumos


def comparar(resumos: dict[str, dict], bases: Path = BASES
             ) -> dict[str, tuple[list[str], list[str]]]:
    saida = {}
    for id_, nova in resumos.items():
        base = json.loads((bases / f"{id_}.json").read_text(
            encoding="utf-8"))
        reg, obs = portao.comparar(base, nova)
        if nova["latencia_ms"]["p95"] < PISO_LATENCIA_MS:
            obs += [r for r in reg if r.startswith("latência")]
            reg = [r for r in reg if not r.startswith("latência")]
        saida[id_] = reg, obs
    return saida


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--versao", type=int, required=True)
    a.add_argument("--aprovar", action="store_true")
    op = a.parse_args()
    resumos = avaliar(op.versao)
    if op.aprovar:
        BASES.mkdir(exist_ok=True)
        for id_, r in resumos.items():
            (BASES / f"{id_}.json").write_text(json.dumps(
                r, indent=1, ensure_ascii=False) + "\n")
        print(f"bases aprovadas: responder-empresa v{op.versao}")
        return 0
    fechado = False
    for id_, (reg, obs) in comparar(resumos).items():
        r = resumos[id_]
        d = r["decisao"]
        print(f"{id_:8} respondeu {d['respondiveis_respondidas']}/"
              f"{r['totais']['respondiveis']}, recusou "
              f"{d['recusas_certas']}/{r['totais']['outras']}, "
              f"completas {r['qualidade']['completas']}")
        for o in obs:
            print(f"         mudou:     {o}")
        for g in reg:
            print(f"         REGRESSÃO: {g}")
        fechado |= bool(reg)
    print("portão fechado: a versão não sobe" if fechado
          else "portão aberto")
    return 1 if fechado else 0


if __name__ == "__main__":
    sys.exit(main())
