"""O dado do pedido que entra no rascunho, conferido pelo dono.

O número do pedido vem do texto do chamado, que o cliente
escreveu; quem ele é vem do portal autenticado ou do cadastro de
e-mails. O pedido só entra no contexto se for daquele cliente.
"""
import re
import sqlite3

NUMERO = re.compile(r"\bpedido (\d{3,6})\b", re.IGNORECASE)
SEM_PEDIDO = "nenhum pedido citado no chamado"


def nomes_dos_clientes(erp: sqlite3.Connection) -> dict[int, str]:
    return {r["id"]: r["razao_social"] for r in
            erp.execute("SELECT id, razao_social FROM clientes")}


def descrever(erp: sqlite3.Connection, cliente: str,
              texto: str) -> str:
    m = NUMERO.search(texto)
    if m is None:
        return SEM_PEDIDO
    linha = erp.execute(
        "SELECT p.id, p.emissao, p.situacao, c.uf"
        " FROM pedidos p JOIN clientes c ON c.id = p.cliente_id"
        " WHERE p.id = ? AND c.razao_social = ?",
        (int(m[1]), cliente)).fetchone()
    if linha is None:
        return (f"o pedido {m[1]} não pertence a este cliente "
                "ou não existe; não informe nada sobre ele")
    return (f"pedido {linha['id']}, emitido em "
            f"{linha['emissao']}, situação {linha['situacao']},"
            f" entrega em {linha['uf']}")
