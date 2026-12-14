"""Resumo gerencial das vendas da Aurora feito por um modelo local: os números não saem da máquina.

    uv run python -m cap05.resumir_vendas --modelo <modelo-local>
"""
import argparse

from aurora_ia import banco_aurora

from .ollama import Ollama

INSTRUCOES = ("Você é analista comercial da Distribuidora Aurora. Escreva um resumo de até 5 linhas, "
              "em português, para a gerente comercial, a partir da tabela recebida. Use só os números "
              "da tabela; não invente dados. Termine com uma recomendação prática.")


def tabela_de_vendas() -> str:
    db = banco_aurora()
    linhas = db.execute(
        """SELECT c.razao_social, p.situacao, round(sum(i.quantidade * i.preco), 2) AS total
           FROM pedidos p JOIN clientes c ON c.id = p.cliente_id
           JOIN itens_pedido i ON i.pedido_id = p.id
           GROUP BY c.razao_social, p.situacao ORDER BY total DESC""").fetchall()
    return "cliente | situação | total (R$)\n" + "\n".join(
        f"{l['razao_social']} | {l['situacao']} | {l['total']:.2f}" for l in linhas)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True)
    a = ap.parse_args()
    ollama = Ollama()
    m = ollama.conversar(a.modelo, [{"role": "system", "content": INSTRUCOES},
                                    {"role": "user", "content": tabela_de_vendas()}])
    print(m.texto.strip(), "\n")
    print(f"tokens: {m.tokens_entrada} de entrada, {m.tokens_saida} de saída | "
          f"{m.tokens_por_segundo} tokens/s | total {m.segundos_total:.1f} s (carga {m.segundos_carga:.1f} s)")
    for carregado in ollama.modelos_carregados():
        print(f"na memória: {carregado['nome']} usa {carregado['memoria_gb']} GB, "
              f"{carregado['na_gpu']:.0%} na GPU")


if __name__ == "__main__":
    main()
