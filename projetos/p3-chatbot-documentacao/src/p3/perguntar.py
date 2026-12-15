"""Uma conversa pela linha de comando, pergunta a pergunta.

uv run python -m p3.perguntar --perfil colaborador \
    "Posso dividir minhas férias em três partes?" \
    "E até quando eu preciso avisar?"
"""
import argparse

from .acesso import usuarios
from .montagem import BANCO, criar_chatbot


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--perfil", default="colaborador",
                      choices=["colaborador", "gestor"])
    args.add_argument("perguntas", nargs="+")
    opcoes = args.parse_args()
    BANCO.parent.mkdir(exist_ok=True)
    bot = criar_chatbot(str(BANCO))
    u = next(x for x in usuarios().values()
             if x.perfil == opcoes.perfil)
    conversa = None
    for p in opcoes.perguntas:
        t = bot.perguntar(u, p, conversa)
        conversa = t.conversa
        print(f"> {p}")
        if t.pergunta_usada != p:
            print(f"  (busca: {t.pergunta_usada})")
        print(f"  {t.texto}")
        for f in t.fontes:
            print(f"    {f}")
        print(f"  [{t.situacao}]")


if __name__ == "__main__":
    main()
