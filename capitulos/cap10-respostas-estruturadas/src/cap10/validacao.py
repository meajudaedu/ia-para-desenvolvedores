"""Regras de negócio que o esquema não expressa.

O esquema garante a forma; quem garante que o SKU existe e que
a unidade bate com a do catálogo é o código, consultando o ERP.
"""
import sqlite3

from .modelos import PedidoExtraido

UNIDADES = {  # como os clientes escrevem -> unidade do catálogo
    "galao": "galão", "galoes": "galão", "galões": "galão",
    "frascos": "frasco", "pacotes": "pacote",
    "caixas": "caixa", "cx": "caixa", "fardos": "fardo",
    "resmas": "resma", "unidades": "unidade", "un": "unidade",
}


def normalizar(unidade: str) -> str:
    u = unidade.strip().lower()
    return UNIDADES.get(u, u)


def pendencias(pedido: PedidoExtraido,
               erp: sqlite3.Connection) -> list[str]:
    """Lista o que impede o lançamento automático."""
    problemas = [f"dúvida do leitor: {d}"
                 for d in pedido.duvidas]
    if pedido.e_pedido and not pedido.itens:
        problemas.append("pedido sem itens")
    for item in pedido.itens:
        if item.sku is None:
            problemas.append(
                f"sem SKU: {item.descricao!r}")
            continue
        linha = erp.execute(
            "SELECT unidade FROM produtos WHERE sku = ?",
            (item.sku,)).fetchone()
        if linha is None:
            problemas.append(f"SKU inexistente: {item.sku}")
        elif normalizar(item.unidade) != linha[0]:
            problemas.append(
                f"{item.sku}: pedido em {item.unidade!r}, "
                f"vendido em {linha[0]!r}")
    return problemas
