"""Provedor simulado: responde sem rede, sem chave e sem custo.

Serve para os testes de todos os laboratórios. As respostas e as falhas são
programadas, então o teste sabe exatamente o que vai acontecer. Cada
resposta programada pode ser um texto ou uma Resposta pronta (com chamadas
de ferramenta, por exemplo).
"""
import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import replace
from typing import Any

from .modelos import Ferramenta, Mensagem, Resposta
from .provedores import FluxoInterrompido

Programada = str | Resposta


def tokens_aproximados(texto: str) -> int:
    """Estimativa grosseira (cerca de 4 caracteres por token), só para simulação.

    A contagem real depende do tokenizador de cada modelo (capítulo 3).
    """
    return max(1, round(len(texto) / 4)) if texto else 0


def _tokens_da_mensagem(m: Mensagem) -> int:
    total = tokens_aproximados(m.conteudo)
    total += sum(tokens_aproximados(c.argumentos) for c in m.chamadas)
    total += sum(tokens_aproximados(r.conteudo) for r in m.resultados)
    return total + 1000 * len(m.anexos)   # valor fixo e arbitrário por anexo


class ProvedorSimulado:
    nome = "simulado"

    def __init__(self, respostas: Iterable[Programada] | Callable[[Sequence[Mensagem]], Programada] = (),
                 *, falhas: Iterable[Exception] = (), interromper_apos: int | None = None) -> None:
        self._gerador = respostas if callable(respostas) else None
        self._fila: list[Programada] = [] if callable(respostas) else list(respostas)
        self._falhas = list(falhas)
        self._interromper_apos = interromper_apos
        self.chamadas: list[list[Mensagem]] = []
        self.opcoes: list[dict[str, Any]] = []   # esquema, ferramentas etc. de cada chamada

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str = "simulado-1",
              max_tokens: int = 1024, temperatura: float | None = None,
              esforco: str | None = None, esquema: dict | None = None,
              ferramentas: Sequence[Ferramenta] = ()) -> Resposta:
        self.chamadas.append(list(mensagens))
        self.opcoes.append({"esquema": esquema, "ferramentas": list(ferramentas)})
        if self._falhas:
            raise self._falhas.pop(0)
        if self._gerador is not None:
            programada = self._gerador(mensagens)
        elif self._fila:
            programada = self._fila.pop(0)
        else:
            programada = "Resposta simulada."
        entrada = sum(_tokens_da_mensagem(m) for m in mensagens)
        if isinstance(programada, Resposta):
            return replace(programada, modelo=modelo, tokens_entrada=entrada)
        saida = min(tokens_aproximados(programada), max_tokens)
        motivo = "limite" if tokens_aproximados(programada) > max_tokens else "fim"
        return Resposta(texto=programada, modelo=modelo, tokens_entrada=entrada,
                        tokens_saida=saida, motivo_parada=motivo)

    def transmitir(self, mensagens: Sequence[Mensagem], *, modelo: str = "simulado-1",
                   max_tokens: int = 1024) -> Iterator[str | Resposta]:
        """Entrega a resposta palavra por palavra; o último item é a Resposta."""
        resposta = self.gerar(mensagens, modelo=modelo, max_tokens=max_tokens)
        pedacos = re.findall(r"\S+\s*", resposta.texto)
        for i, pedaco in enumerate(pedacos):
            if self._interromper_apos is not None and i == self._interromper_apos:
                raise FluxoInterrompido("conexão caiu no meio do fluxo (simulado)")
            yield pedaco
        yield resposta
