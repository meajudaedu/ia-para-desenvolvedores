"""Migração do banco, num passo separado do serviço.

    python -m p6.migrar

Só este passo conhece a senha do dono das tabelas; o serviço
recebe a URL do papel do app, que não fura a política de linha.

    BANCO_DONO_FILE     URL com o dono (cria esquema e papéis)
    BANCO_APP_FILE      URL do app (o usuário e a senha valem)
    BANCO_PAINEL_FILE   URL do painel
"""
from .banco import migrar
from .config import segredo


def main() -> None:
    migrar(segredo("BANCO_DONO"), segredo("BANCO_APP"),
           segredo("BANCO_PAINEL"))
    print("banco migrado: esquema plataforma")


if __name__ == "__main__":
    main()
