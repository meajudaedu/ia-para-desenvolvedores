"""Provedor simulado: responde sem rede, sem chave e sem custo.

Serve para os testes de todos os laboratórios. As respostas e as falhas são
programadas, então o teste sabe exatamente o que vai acontecer.
"""
from collections.abc import Callable, Iterable, Sequence

from .modelos import Mensagem, Resposta


def tokens_aproximados(texto: str) -> int:
    """Estimativa grosseira (cerca de 4 caracteres por token), só para simulação.

    A contagem real depende do tokenizador de cada modelo (capítulo 3).
    """
    return max(1, round(len(texto) / 4)) if texto else 0


class ProvedorSimulado:
    nome = "simulado"

    def __init__(self, respostas: Iterable[str] | Callable[[Sequence[Mensagem]], str] = (),
                 *, falhas: Iterable[Exception] = ()) -> None:
        self._gerador = respostas if callable(respostas) else None
        self._fila = [] if callable(respostas) else list(respostas)
        self._falhas = list(falhas)
        self.chamadas: list[list[Mensagem]] = []

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str = "simulado-1",
              max_tokens: int = 1024, temperatura: float | None = None,
              esforco: str | None = None) -> Resposta:
        self.chamadas.append(list(mensagens))
        if self._falhas:
            raise self._falhas.pop(0)
        if self._gerador is not None:
            texto = self._gerador(mensagens)
        elif self._fila:
            texto = self._fila.pop(0)
        else:
            texto = "Resposta simulada."
        entrada = sum(tokens_aproximados(m.conteudo) for m in mensagens)
        saida = min(tokens_aproximados(texto), max_tokens)
        return Resposta(texto=texto, modelo=modelo, tokens_entrada=entrada, tokens_saida=saida)
