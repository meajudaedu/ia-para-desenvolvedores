"""Os sete e-mails do capítulo 10 em cada provedor.

uv run python -m cap21.trocar
"""
from aurora_ia import banco_aurora
from cap10.extrator import PROMPT, processar
from cap10.gravacoes import provedor_gravado

from .fio import provedor_falso
from .gravadas import emails, remetentes, textos

FORMATOS = ("openai", "anthropic", "ollama")


def onde_foi(corpo: dict) -> str:
    """Onde o SDK pôs o esquema e as instruções do sistema."""
    if "text" in corpo:
        return "text.format", "instructions"
    if "output_config" in corpo:
        return "output_config.format", "system"
    return "format", "messages[0]"


def main() -> None:
    erp, rem, todos = banco_aurora(), remetentes(), emails()
    colunas = {"simulado": provedor_gravado(PROMPT)}
    servidores = {}
    for f in FORMATOS:
        colunas[f], servidores[f] = provedor_falso(f, textos())
    cab = f"{'e-mail':8}" + "".join(f"{c:11}" for c in colunas)
    print(cab.rstrip())
    for nome, bruto in todos.items():
        destinos = [processar(bruto, p, "modelo-x", erp,
                              rem).destino
                    for p in colunas.values()]
        linha = f"{nome[:2]:8}" + "".join(f"{d:11}"
                                          for d in destinos)
        print(linha.rstrip())
    print("\nno corpo do pedido HTTP de cada SDK:")
    for f, s in servidores.items():
        esquema, instrucoes = onde_foi(s.recebidos[0])
        print(f"  {f:10} esquema: {esquema:21} "
              f"sistema: {instrucoes}")
    print("pedidos HTTP: " + ", ".join(
        f"{f} {len(s.recebidos)}" for f, s in servidores.items()))


if __name__ == "__main__":
    main()
