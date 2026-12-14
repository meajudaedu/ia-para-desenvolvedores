"""Bancada de geração: o mesmo pedido, várias configurações, várias repetições.

Mede tokens, tempo e o quanto as respostas variam entre uma repetição e outra.

    uv run python -m cap03.bancada --provedor ollama --modelo <modelo> --temperaturas 0,0.7,1.2
    uv run python -m cap03.bancada --provedor openai --modelo <modelo> --esforcos low,medium,high
    uv run python -m cap03.bancada --provedor anthropic --modelo <modelo> --esforcos low,high
    uv run python -m cap03.bancada --idiomas --provedor <provedor> --modelo <modelo>
"""
import argparse
import csv
import statistics
import time
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from itertools import combinations

from aurora_ia import ErroDoProvedor, ErroPermanente, Mensagem, criar_provedor

PEDIDO = ("Escreva o assunto de um e-mail curto avisando o cliente que o boleto "
          "do pedido 10459 vence amanhã. Responda só com o assunto.")

IDIOMAS = {
    "português": "O cliente pediu a segunda via do boleto vencido e quer saber se haverá cobrança de juros.",
    "inglês": "The customer asked for a copy of the overdue invoice and wants to know if interest will be charged.",
}


@dataclass
class Linha:
    configuracao: str
    repeticoes: int
    respostas_distintas: int
    semelhanca_media: float      # 1,0 = todas as respostas iguais
    tokens_entrada: float
    tokens_saida: float
    segundos: float
    exemplo: str


def medir_variacao(respostas: list[str]) -> tuple[int, float]:
    """Quantas respostas diferentes e quão parecidas elas são, em média (0 a 1)."""
    pares = list(combinations(respostas, 2))
    semelhanca = statistics.fmean(SequenceMatcher(None, a, b).ratio() for a, b in pares) if pares else 1.0
    return len(set(r.strip() for r in respostas)), round(semelhanca, 3)


def rodar(provedor, modelo: str, rotulo: str, opcoes: dict, repeticoes: int, max_tokens: int) -> Linha | str:
    respostas, entrada, saida, tempos = [], [], [], []
    for _ in range(repeticoes):
        inicio = time.perf_counter()
        try:
            r = provedor.gerar([Mensagem("user", PEDIDO)], modelo=modelo, max_tokens=max_tokens, **opcoes)
        except ErroPermanente as e:
            return f"{rotulo}: recusado pelo provedor ({e})"
        tempos.append(time.perf_counter() - inicio)
        respostas.append(r.texto)
        entrada.append(r.tokens_entrada + r.tokens_cache)
        saida.append(r.tokens_saida)
    distintas, semelhanca = medir_variacao(respostas)
    return Linha(rotulo, repeticoes, distintas, semelhanca, statistics.fmean(entrada), statistics.fmean(saida),
                 round(statistics.fmean(tempos), 2), respostas[0].strip()[:60])


def configuracoes(temperaturas: str, esforcos: str) -> list[tuple[str, dict]]:
    lista: list[tuple[str, dict]] = [("padrão do provedor", {})]
    lista += [(f"temperatura {t}", {"temperatura": float(t)}) for t in temperaturas.split(",") if t]
    lista += [(f"esforço {e}", {"esforco": e}) for e in esforcos.split(",") if e]
    return lista


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provedor", default=None)
    ap.add_argument("--modelo", default="simulado-1")
    ap.add_argument("--temperaturas", default="")
    ap.add_argument("--esforcos", default="")
    ap.add_argument("--repeticoes", type=int, default=5)
    ap.add_argument("--max-tokens", type=int, default=200)
    ap.add_argument("--idiomas", action="store_true", help="compara os tokens do mesmo texto em português e inglês")
    a = ap.parse_args()
    provedor = criar_provedor(a.provedor)

    if a.idiomas:
        for idioma, texto in IDIOMAS.items():
            r = provedor.gerar([Mensagem("user", texto)], modelo=a.modelo, max_tokens=1)
            print(f"{idioma:<10} {len(texto.split()):>3} palavras  {r.tokens_entrada + r.tokens_cache:>4} tokens de entrada")
        return

    linhas = []
    for rotulo, opcoes in configuracoes(a.temperaturas, a.esforcos):
        try:
            resultado = rodar(provedor, a.modelo, rotulo, opcoes, a.repeticoes, a.max_tokens)
        except ErroDoProvedor as e:
            resultado = f"{rotulo}: falhou ({e})"
        if isinstance(resultado, str):
            print(resultado)
        else:
            linhas.append(resultado)

    print(f"{'configuração':<22}{'distintas':>10}{'semelhança':>12}{'tok. entrada':>14}{'tok. saída':>12}{'seg.':>7}")
    for l in linhas:
        print(f"{l.configuracao:<22}{l.respostas_distintas:>7}/{l.repeticoes:<2}{l.semelhanca_media:>12.3f}"
              f"{l.tokens_entrada:>14.0f}{l.tokens_saida:>12.1f}{l.segundos:>7.2f}")
    with open("resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(Linha.__dataclass_fields__))
        w.writeheader()
        w.writerows(asdict(l) for l in linhas)


if __name__ == "__main__":
    main()
