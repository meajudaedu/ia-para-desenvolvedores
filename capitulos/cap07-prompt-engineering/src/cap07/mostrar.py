"""Mostra o prompt renderizado para um caso de regressão.

    uv run python -m cap07.mostrar revisar-diff sql-concatenado
"""
import sys

from .biblioteca import carregar, renderizar
from .regressao import casos


def texto_renderizado(nome: str, caso: str,
                      versao: int | None = None) -> str:
    prompt = carregar(nome, versao)
    (c,) = [c for c in casos(nome) if c["id"] == caso]
    partes = [f"### {m.papel}\n{m.conteudo}"
              for m in renderizar(prompt, **c["variaveis"])]
    return "\n\n".join(partes) + "\n"


if __name__ == "__main__":
    print(texto_renderizado(*sys.argv[1:3]), end="")
