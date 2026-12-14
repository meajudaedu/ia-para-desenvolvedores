"""As ferramentas que o assistente pode pedir.

Cada ferramenta tem um modelo Pydantic para os argumentos (que
gera o esquema enviado ao provedor e valida o que volta), uma
função que roda no nosso código e a marca de escrita. Toda
consulta aplica a permissão do usuário; o modelo nunca escolhe
quem ele é.
"""
import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from aurora_ia import Ferramenta, estrito
from pydantic import BaseModel, ConfigDict, Field

from .usuarios import Usuario


class SemPermissao(Exception):
    pass


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BuscarClientes(Args):
    termo: str = Field(description="Parte da razão social")


class ConsultarProduto(Args):
    termo: str = Field(description="SKU ou parte da descrição")


class ConsultarEstoque(Args):
    sku: str


class ListarPedidos(Args):
    cliente_id: int
    situacao: Literal["aberto", "faturado", "entregue",
                      "cancelado"] | None


class ItemNovo(Args):
    sku: str
    quantidade: int = Field(gt=0, le=1000)


class CriarPedido(Args):
    cliente_id: int
    itens: list[ItemNovo]


def _linhas(cur: sqlite3.Cursor) -> str:
    nomes = [c[0] for c in cur.description]
    return json.dumps([dict(zip(nomes, l)) for l in cur],
                      ensure_ascii=False, default=str)


def _dono(erp, quem: Usuario, cliente_id: int) -> None:
    linha = erp.execute(
        "SELECT vendedor FROM clientes WHERE id = ?",
        (cliente_id,)).fetchone()
    if linha is None:
        raise SemPermissao(f"cliente {cliente_id} não existe")
    if quem.papel == "vendedor" and linha[0] != quem.vendedor:
        raise SemPermissao(
            f"sem permissão para o cliente {cliente_id}")


def buscar_clientes(erp, quem: Usuario,
                    a: BuscarClientes) -> str:
    sql = ("SELECT id, razao_social, cidade, uf, limite_credito"
           " FROM clientes WHERE razao_social LIKE ?")
    params: list = [f"%{a.termo}%"]
    if quem.papel == "vendedor":
        sql += " AND vendedor = ?"
        params.append(quem.vendedor)
    return _linhas(erp.execute(sql, params))


def consultar_produto(erp, quem: Usuario,
                      a: ConsultarProduto) -> str:
    return _linhas(erp.execute(
        "SELECT sku, descricao, unidade, preco FROM produtos"
        " WHERE sku = ? OR descricao LIKE ?",
        (a.termo.upper(), f"%{a.termo}%")))


def consultar_estoque(erp, quem: Usuario,
                      a: ConsultarEstoque) -> str:
    return _linhas(erp.execute(
        "SELECT deposito, quantidade FROM estoque"
        " WHERE sku = ?", (a.sku,)))


def listar_pedidos(erp, quem: Usuario,
                   a: ListarPedidos) -> str:
    _dono(erp, quem, a.cliente_id)
    sql = ("SELECT id, emissao, situacao FROM pedidos"
           " WHERE cliente_id = ?")
    params: list = [a.cliente_id]
    if a.situacao:
        sql += " AND situacao = ?"
        params.append(a.situacao)
    return _linhas(erp.execute(sql, params))


def validar_pedido(erp, quem: Usuario, a: CriarPedido) -> None:
    """Confere antes de pedir aprovação (e de novo ao aprovar)."""
    _dono(erp, quem, a.cliente_id)
    for item in a.itens:
        if erp.execute("SELECT 1 FROM produtos WHERE sku = ?",
                       (item.sku,)).fetchone() is None:
            raise SemPermissao(f"SKU inexistente: {item.sku}")


@dataclass(frozen=True)
class Registrada:
    definicao: Ferramenta
    args: type[Args]
    funcao: Callable | None   # None: escrita, vai para aprovação
    escrita: bool = False


def _definir(nome: str, descricao: str, args: type[Args],
             funcao: Callable | None) -> Registrada:
    esquema = estrito(args.model_json_schema())
    return Registrada(Ferramenta(nome, descricao, esquema),
                      args, funcao, escrita=funcao is None)


FERRAMENTAS = {r.definicao.nome: r for r in [
    _definir("buscar_clientes",
             "Clientes da carteira do usuário pelo nome.",
             BuscarClientes, buscar_clientes),
    _definir("consultar_produto",
             "Produto por SKU ou descrição, com preço de tabela.",
             ConsultarProduto, consultar_produto),
    _definir("consultar_estoque",
             "Quantidade em estoque de um SKU por depósito.",
             ConsultarEstoque, consultar_estoque),
    _definir("listar_pedidos",
             "Pedidos de um cliente, opcionalmente por situação.",
             ListarPedidos, listar_pedidos),
    _definir("criar_pedido",
             "Registra um pedido para aprovação de um gerente. "
             "O pedido só existe depois de aprovado.",
             CriarPedido, None),
]}
