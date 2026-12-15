"""Mede o efeito do limiar no teste do capítulo 15.

    uv run python -m cap16.avaliar

Para cada limiar: quantos chamados seguem sozinhos, quantos
desses estão certos e quantos vão para revisão humana.
"""
from collections import Counter

from .classificador import DADOS, Cascata, Tfidf, ler

LIMIARES = (0.0, 0.4, 0.5, 0.6, 0.7)


def medir(cascata: Cascata, textos, filas) -> Counter:
    n = Counter()
    for texto, fila in zip(textos, filas):
        d = cascata.decidir(texto)
        if d.automatico:
            n["auto"] += 1
            n["erros"] += d.fila != fila
            n[d.origem] += 1
    return n


def main() -> None:
    textos, filas = ler(DADOS / "teste.csv")
    tfidf = Tfidf()
    total = len(textos)
    n = medir(Cascata(tfidf, 2.0), textos, filas)
    print(f"teste: {total} chamados; regras decidem"
          f" {n['regra']}, com {n['erros']} erros")
    print("limiar  regras  sozinhos  erros  acerto  revisão")
    for limiar in LIMIARES:
        for regras in (False, True):
            n = medir(Cascata(tfidf, limiar, regras=regras),
                      textos, filas)
            acerto = 1 - n["erros"] / n["auto"]
            usa = "sim" if regras else "não"
            print(f"{limiar:>6.1f}  {usa:>6}"
                  f"  {n['auto']:>8}  {n['erros']:>5}"
                  f"  {acerto:>6.1%}  {total - n['auto']:>7}")


if __name__ == "__main__":
    main()
