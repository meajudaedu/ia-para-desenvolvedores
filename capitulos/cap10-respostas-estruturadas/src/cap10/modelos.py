"""O contrato da extração: o que o modelo pode devolver.

O mesmo modelo Pydantic gera o JSON Schema enviado ao provedor
e valida a resposta que volta. Um campo que não existe aqui não
tem como chegar ao ERP.
"""
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ItemExtraido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str | None = Field(
        description="SKU do catálogo, ou null se houver dúvida")
    descricao: str = Field(
        description="O produto como o cliente escreveu")
    quantidade: int = Field(gt=0, le=10_000)
    unidade: str = Field(
        description="A unidade como o cliente escreveu")


class PedidoExtraido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    e_pedido: bool
    itens: list[ItemExtraido]
    entrega_desejada: date | None
    observacoes: str | None
    duvidas: list[str] = Field(
        description="O que o leitor não conseguiu decidir")


class ItemDoErp(BaseModel):
    sku: str
    quantidade: int


class PedidoParaErp(BaseModel):
    """Corpo do POST /pedidos da API interna de pedidos."""

    cliente_id: int
    itens: list[ItemDoErp]
