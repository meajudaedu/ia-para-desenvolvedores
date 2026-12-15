"""Quanto cada camada do assistente acha, nos cinco cenários.

    uv run python -m p1.avaliar

Compara os apontamentos com dados/gabarito.yaml. Cobertura: dos
defeitos do gabarito, quantos a camada achou. Precisão: dos
apontamentos da camada, quantos correspondem a um defeito. Um
apontamento sem par é ruído para quem revisa.

Com as gravações escritas à mão, o número mede o encanamento,
não um modelo. Para medir um modelo, grave com --gravar e rode
de novo (capítulo 22).
"""
import tempfile
from pathlib import Path

import yaml
from cap24.precos import carregar as carregar_precos

from . import cenarios
from .assistente import revisar_branch
from .gravado import ProvedorGravado
from .revisor import Cache

CAMADAS = ("regra", "modelo", "teste")


def acerta(a, d: dict) -> bool:
    if a.arquivo != d["arquivo"]:
        return False
    if a.tipo in d.get("tipos", []):
        return True
    if a.linha and "linha" in d and abs(a.linha - d["linha"]) <= 2:
        return True
    return any(p in a.texto for p in d.get("palavras", []))


def fontes(a) -> list[str]:
    return [a.fonte] + ([a.tambem_por] if a.tambem_por else [])


def avaliar(provedor, trabalho: Path) -> dict:
    gabarito = yaml.safe_load(
        (cenarios.DADOS / "gabarito.yaml").read_text("utf-8"))
    achados = {c: set() for c in CAMADAS}
    contagem = {c: [0, 0] for c in CAMADAS}  # com par, total
    todos, cenario_ok = set(), {}
    for nome in cenarios.nomes():
        repo = cenarios.preparar(trabalho, nome)
        r = revisar_branch(repo, provedor, "gravado", Cache(),
                           carregar_precos(), "claude-sonnet-5-5",
                           cenarios.descricao(nome))
        defeitos = gabarito[nome]
        todos |= {(nome, d["id"]) for d in defeitos}
        for a in r.apontamentos:
            if a.tipo == "teste-passou":
                continue
            pares = [d["id"] for d in defeitos if acerta(a, d)]
            for f in fontes(a):
                contagem[f][1] += 1
                contagem[f][0] += bool(pares)
                achados[f] |= {(nome, p) for p in pares}
        cenario_ok[nome] = r.situacao
    return {"todos": todos, "achados": achados,
            "contagem": contagem, "situacao": cenario_ok}


def main() -> None:
    provedor = ProvedorGravado(cenarios.DADOS / "gravacoes.yaml")
    with tempfile.TemporaryDirectory() as tmp:
        res = avaliar(provedor, Path(tmp))
    achados = res["achados"]
    total = len(res["todos"])
    print(f"{'camada':8} {'cobertura':>12} {'precisão':>12}")
    for c in CAMADAS:
        com_par, n = res["contagem"][c]
        print(f"{c:8} {len(achados[c]):>5} de {total:<4}"
              f"{com_par:>5} de {n:<4}")
    todas = set().union(*achados.values())
    print(f"{'todas':8} {len(todas):>5} de {total:<4}")
    for nome, d in sorted(res["todos"] - todas):
        print(f"ninguém achou: {nome}, {d}")
    for nome, situacao in res["situacao"].items():
        print(f"  {nome}: {situacao}")


if __name__ == "__main__":
    main()
