"""Executa as duas tarefas em vários modelos e compara qualidade, aderência, tempo e custo.

    uv run python -m cap04.comparar --modelos openai:<modelo>,anthropic:<modelo>,ollama:<modelo> \
        --precos ../../modelos/precos.toml --repeticoes 3
"""
import argparse
import statistics
import time
import tomllib
from decimal import Decimal

from aurora_ia import ErroDoProvedor, Mensagem, Preco, criar_provedor, custo

from .avaliar import avaliar_extracao, avaliar_programacao
from .tarefas import EXTRACAO, PROGRAMACAO

TAREFAS = {"programação": (PROGRAMACAO, avaliar_programacao), "extração": (EXTRACAO, avaliar_extracao)}


def carregar_precos(caminho: str | None) -> dict[str, Preco]:
    if not caminho:
        return {}
    with open(caminho, "rb") as f:
        dados = tomllib.load(f)
    return {nome: Preco(Decimal(str(p["entrada"])), Decimal(str(p["saida"])), Decimal(str(p.get("cache", 0))))
            for nome, p in dados.get("modelos", {}).items()}


def avaliar_modelo(provedor, modelo: str, tarefa: str, repeticoes: int, preco: Preco | None) -> dict:
    pedido, avaliar = TAREFAS[tarefa]
    notas, aderencias, tempos, custos, obs = [], [], [], [], ""
    for _ in range(repeticoes):
        inicio = time.perf_counter()
        r = provedor.gerar([Mensagem("user", pedido)], modelo=modelo, max_tokens=4000)
        tempos.append(time.perf_counter() - inicio)
        nota, aderente, obs = avaliar(r.texto)
        notas.append(nota)
        aderencias.append(aderente)
        if preco:
            custos.append(custo(r, preco))
    return {"modelo": modelo, "tarefa": tarefa, "nota": statistics.fmean(notas),
            "aderencia": sum(aderencias) / repeticoes, "segundos": statistics.fmean(tempos),
            "custo_usd": (sum(custos) / repeticoes) if custos else None, "observacao": obs}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", default="simulado:simulado-1", help="lista provedor:modelo separada por vírgula")
    ap.add_argument("--precos", default=None)
    ap.add_argument("--repeticoes", type=int, default=3)
    a = ap.parse_args()
    precos = carregar_precos(a.precos)
    print(f"{'modelo':<22}{'tarefa':<13}{'nota':>6}{'aderência':>11}{'seg.':>7}{'custo US$':>12}")
    for item in a.modelos.split(","):
        nome_provedor, modelo = item.split(":", 1)
        provedor = criar_provedor(nome_provedor)
        for tarefa in TAREFAS:
            try:
                l = avaliar_modelo(provedor, modelo, tarefa, a.repeticoes, precos.get(modelo))
            except ErroDoProvedor as e:
                print(f"{modelo:<22}{tarefa:<13} falhou: {e}")
                continue
            c = f"{l['custo_usd']:.5f}" if l["custo_usd"] is not None else "-"
            print(f"{modelo[:21]:<22}{tarefa:<13}{l['nota']:>6.2f}{l['aderencia']:>11.0%}{l['segundos']:>7.1f}{c:>12}")


if __name__ == "__main__":
    main()
