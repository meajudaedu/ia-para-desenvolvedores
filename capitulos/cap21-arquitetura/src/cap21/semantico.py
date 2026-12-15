"""Cache semântico: o acerto que economiza e o que engana.

uv run python -m cap21.semantico [--limiar 0.9]
AURORA_EMBEDDINGS=local para o modelo de embeddings real.

As respostas do "modelo" são fixas e ilustrativas.
"""
import argparse

from aurora_ia import Mensagem, ProvedorSimulado
from cap13.embeddings import criar_embedder

from .cache import CacheSemantico

INSTRUCOES = "Responda sobre entregas da Distribuidora Aurora."
RESPOSTAS = {"Goiânia": "Em Goiânia, entregamos no dia útil "
                        "seguinte ao pedido.",
             "Anápolis": "Em Anápolis, entregamos em até dois "
                         "dias úteis."}
PERGUNTAS = [
    "Qual o prazo de entrega para Goiânia?",
    "Qual o prazo de entrega para Goiânia",
    "Em quantos dias vocês entregam em Goiânia?",
    "Qual o prazo de entrega para Anápolis?",
]


def modelo(mensagens) -> str:
    pergunta = mensagens[-1].conteudo
    return next(r for c, r in RESPOSTAS.items() if c in pergunta)


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--limiar", type=float, default=0.9)
    limiar = args.parse_args().limiar
    embedder = criar_embedder()
    provedor = ProvedorSimulado(modelo)
    cache = CacheSemantico(provedor, "aurora", embedder, limiar)
    print(f"embeddings: {embedder.nome}; limiar {limiar}")
    for p in PERGUNTAS:
        msgs = [Mensagem("system", INSTRUCOES),
                Mensagem("user", p)]
        antes = cache.placar.acertos
        r = cache.gerar(msgs, modelo="assistente")
        u = cache.ultimo
        nota = f"{u[0]:.3f}" if u else "  -  "
        acertou = cache.placar.acertos > antes
        fonte = "cache" if acertou else "modelo"
        cidade = next(c for c in RESPOSTAS if c in p)
        certo = "ok  " if cidade in r.texto else "ERRO"
        print(f"{nota} {fonte:6} {certo} {p}")
    print(f"chamadas ao modelo: {len(provedor.chamadas)} de "
          f"{len(PERGUNTAS)}")


if __name__ == "__main__":
    main()
