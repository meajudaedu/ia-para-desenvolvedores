"""O que o modelo devolve sobre cada documento."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DocumentoLido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["nota_fiscal", "boleto", "comprovante", "outro"]
    legibilidade: Literal["boa", "parcial", "ruim"]
    emitente: str | None = Field(
        description="Quem emitiu a nota, o beneficiário do "
                    "boleto ou quem pagou, no comprovante")
    emitente_cnpj: str | None
    destinatario_cnpj: str | None
    numero: str | None = Field(description="Número da nota")
    data: date | None = Field(
        description="Emissão da nota ou data do pagamento")
    vencimento: date | None
    valor: str | None = Field(
        description="Valor total impresso, só dígitos e "
                    "ponto decimal, ex.: 1580.00")
    chave_acesso: str | None = Field(
        description="44 caracteres, sem espaços")
    linha_digitavel: str | None
    observacoes: list[str]
