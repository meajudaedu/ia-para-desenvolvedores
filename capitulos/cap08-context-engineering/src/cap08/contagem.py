"""Contadores de tokens. O montador aceita qualquer um deles.

A conta aproximada serve para testes e para ter uma ideia. Para
decidir o que cabe na janela de um modelo, use o contador do
próprio provedor: cada modelo tem o seu tokenizador.
"""
from typing import Any, Protocol

from aurora_ia import tokens_aproximados


class Contador(Protocol):
    def contar(self, texto: str) -> int: ...


class ContadorAproximado:
    """Cerca de 4 caracteres por token, sem rede."""

    def contar(self, texto: str) -> int:
        return tokens_aproximados(texto)


class _ComCache:
    """Cada contagem remota é uma chamada de rede; guarde."""

    def __init__(self, cliente: Any, modelo: str) -> None:
        self.cliente, self.modelo = cliente, modelo
        self._cache: dict[str, int] = {}

    def contar(self, texto: str) -> int:
        if texto not in self._cache:
            self._cache[texto] = self._contar(texto)
        return self._cache[texto]

    def _contar(self, texto: str) -> int:
        raise NotImplementedError


class ContadorAnthropic(_ComCache):
    def _contar(self, texto: str) -> int:
        r = self.cliente.messages.count_tokens(
            model=self.modelo,
            messages=[{"role": "user", "content": texto}])
        return r.input_tokens


class ContadorOpenAI(_ComCache):
    def _contar(self, texto: str) -> int:
        r = self.cliente.responses.input_tokens.count(
            model=self.modelo, input=texto)
        return r.input_tokens
