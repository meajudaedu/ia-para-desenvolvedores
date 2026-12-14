"""Tipos de dados trocados entre a aplicação e qualquer provedor de IA."""
from dataclasses import dataclass
from typing import Literal

Papel = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class Mensagem:
    papel: Papel
    conteudo: str


@dataclass(frozen=True, slots=True)
class Resposta:
    """Resposta normalizada de um provedor.

    Cada provedor conta tokens de um jeito; o adaptador de cada um converte
    para esta forma:
      tokens_entrada  tokens de entrada cobrados a preço cheio
      tokens_cache    tokens de entrada lidos do cache (preço reduzido)
      tokens_saida    tokens gerados pelo modelo
    """

    texto: str
    modelo: str
    tokens_entrada: int
    tokens_saida: int
    tokens_cache: int = 0

    def __post_init__(self) -> None:
        if min(self.tokens_entrada, self.tokens_saida, self.tokens_cache) < 0:
            raise ValueError("contagem de tokens não pode ser negativa")
