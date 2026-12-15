"""Grava o mês simulado do capítulo 24 no banco de produção.

    docker compose run --rm painel python -m cap25.semear
"""
from cap24 import consumo, simular
from cap24.precos import carregar
from cap25.config import url_do_banco


def main() -> None:
    con = consumo.conectar(url_do_banco())
    con.execute("TRUNCATE consumo")
    n = consumo.gravar(con, simular.novembro(), carregar())
    print(f"{n} chamadas gravadas")


if __name__ == "__main__":
    main()
