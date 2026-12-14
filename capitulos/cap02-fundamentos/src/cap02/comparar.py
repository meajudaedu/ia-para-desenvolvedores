"""Compara o classificador tradicional com uma LLM nos mesmos chamados.

    uv run python -m cap02.comparar                    # só o classificador tradicional
    AURORA_PROVEDOR=ollama AURORA_MODELO=<modelo> uv run python -m cap02.comparar --llm 100
"""
import argparse
import os
import time

from sklearn.metrics import accuracy_score, classification_report, f1_score

from aurora_ia import criar_provedor

from .classificador_llm import classificar
from .classificador_ml import criar_modelo
from .dados import carregar_chamados, dividir_aleatorio, dividir_por_modelo


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", type=int, default=0, help="quantos chamados de teste mandar para a LLM")
    args = ap.parse_args()

    textos, rotulos, grupos = carregar_chamados()
    ingenua = dividir_aleatorio(textos, rotulos)
    previstos = criar_modelo().fit(ingenua.x_treino, ingenua.y_treino).predict(ingenua.x_teste)
    print(f"Divisão aleatória (com vazamento): acurácia {accuracy_score(ingenua.y_teste, previstos):.3f}")

    d = dividir_por_modelo(textos, rotulos, grupos)
    modelo = criar_modelo()
    inicio = time.perf_counter()
    modelo.fit(d.x_treino, d.y_treino)
    treino_s = time.perf_counter() - inicio
    inicio = time.perf_counter()
    previstos = modelo.predict(d.x_teste)
    por_chamado_ms = (time.perf_counter() - inicio) / len(d.x_teste) * 1000
    print(f"Divisão por frase-modelo: treino {len(d.x_treino)}, teste {len(d.x_teste)} chamados")
    print(f"Treino: {treino_s:.2f} s | classificação: {por_chamado_ms:.3f} ms por chamado")
    print(f"Acurácia: {accuracy_score(d.y_teste, previstos):.3f} | "
          f"F1 macro: {f1_score(d.y_teste, previstos, average='macro'):.3f}")
    print(classification_report(d.y_teste, previstos, digits=3))
    x_teste, y_teste = d.x_teste, d.y_teste

    if args.llm:
        provedor = criar_provedor()
        nome_modelo = os.environ.get("AURORA_MODELO", "simulado-1")
        amostra = list(zip(x_teste, y_teste))[: args.llm]
        acertos = tokens_entrada = tokens_saida = 0
        inicio = time.perf_counter()
        for texto, esperado in amostra:
            categoria, resposta = classificar(provedor, texto, modelo=nome_modelo)
            acertos += categoria == esperado
            tokens_entrada += resposta.tokens_entrada
            tokens_saida += resposta.tokens_saida
        segundos = time.perf_counter() - inicio
        n = len(amostra)
        print(f"LLM ({provedor.nome}, {nome_modelo}) em {n} chamados: acurácia {acertos / n:.3f}")
        print(f"  {segundos / n * 1000:.0f} ms por chamado | tokens por chamado: "
              f"{tokens_entrada / n:.0f} de entrada e {tokens_saida / n:.1f} de saída")


if __name__ == "__main__":
    main()
