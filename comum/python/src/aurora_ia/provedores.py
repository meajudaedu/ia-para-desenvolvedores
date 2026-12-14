"""Contrato que todo provedor de IA cumpre e os erros que ele pode levantar.

As regras de negócio da Aurora dependem só deste contrato, nunca do SDK de
um fornecedor. Trocar de provedor é escrever outro adaptador (capítulo 21).
"""
from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from .modelos import Mensagem, Resposta


class ErroDoProvedor(Exception):
    """Base de todos os erros vindos de um provedor."""

    def __init__(self, mensagem: str, *, status: int | None = None) -> None:
        super().__init__(mensagem)
        self.status = status


class ErroTransitorio(ErroDoProvedor):
    """Vale a pena tentar de novo: limite de taxa, sobrecarga ou timeout."""

    def __init__(self, mensagem: str, *, status: int | None = None,
                 espera_sugerida: float | None = None) -> None:
        super().__init__(mensagem, status=status)
        self.espera_sugerida = espera_sugerida  # segundos, vindos do Retry-After


class ErroPermanente(ErroDoProvedor):
    """Repetir não adianta: requisição inválida, credencial errada, sem permissão."""


STATUS_TRANSITORIOS = frozenset({408, 429})


def erro_para_status(status: int, mensagem: str,
                     espera_sugerida: float | None = None) -> ErroDoProvedor:
    """Converte o status HTTP de uma resposta de erro no tipo de erro certo."""
    if status in STATUS_TRANSITORIOS or status >= 500:
        return ErroTransitorio(mensagem, status=status, espera_sugerida=espera_sugerida)
    return ErroPermanente(mensagem, status=status)


@runtime_checkable
class ProvedorLLM(Protocol):
    nome: str

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str,
              max_tokens: int = 1024) -> Resposta:
        """Envia as mensagens ao modelo e devolve a resposta normalizada."""
        ...
