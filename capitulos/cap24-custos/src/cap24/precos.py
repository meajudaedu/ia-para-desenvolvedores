"""Tabela de preços com data de consulta e fonte.

O preço não mora no código: vem de um arquivo com a data em que
foi copiado da página oficial. O custo de cada chamada é gravado
no momento em que ela acontece, com a tabela daquele dia, e nunca
é recalculado com uma tabela mais nova.
"""
import os
import tomllib
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

# No container, os arquivos de dados ficam fora do pacote
# instalado; CAP24_DADOS diz onde (capítulo 25).
DADOS = Path(os.environ.get(
    "CAP24_DADOS", Path(__file__).resolve().parents[2] / "dados"))
MILHAO = Decimal(1_000_000)
VALIDADE_DIAS = 90


@dataclass(frozen=True)
class Preco:
    provedor: str
    entrada: Decimal
    cache_gravado: Decimal
    cache_lido: Decimal
    saida: Decimal
    lote: Decimal


@dataclass(frozen=True)
class Uso:
    """Tokens de uma chamada, já normalizados.

    `entrada` não inclui os tokens de cache. A OpenAI devolve
    `input_tokens` com os lidos do cache dentro; a Anthropic
    devolve os três separados. Normalize antes de gravar.
    """
    entrada: int
    saida: int
    cache_lido: int = 0
    cache_gravado: int = 0
    buscas: int = 0


@dataclass(frozen=True)
class Tabela:
    consultado_em: date
    fontes: dict[str, str]
    modelos: dict[str, Preco]
    busca_web: Decimal

    def custo(self, modelo: str, uso: Uso,
              lote: bool = False) -> Decimal:
        p = self.modelos[modelo]
        tokens = (uso.entrada * p.entrada
                  + uso.cache_gravado * p.cache_gravado
                  + uso.cache_lido * p.cache_lido
                  + uso.saida * p.saida) / MILHAO
        if lote:
            tokens *= p.lote
        return tokens + uso.buscas * self.busca_web

    def custo_sem_cache(self, modelo: str, uso: Uso) -> Decimal:
        """Quanto a chamada custaria com o cache desligado."""
        tudo = uso.entrada + uso.cache_lido + uso.cache_gravado
        return self.custo(modelo, Uso(tudo, uso.saida,
                                      buscas=uso.buscas))

    def vencida(self, hoje: date) -> bool:
        return (hoje - self.consultado_em).days > VALIDADE_DIAS


def de_openai(input_tokens: int, cached_tokens: int,
              output_tokens: int) -> Uso:
    """Normaliza o `usage` da OpenAI (cache dentro da entrada)."""
    return Uso(input_tokens - cached_tokens, output_tokens,
               cache_lido=cached_tokens)


def carregar(arquivo: Path = DADOS / "precos.toml") -> Tabela:
    bruto = tomllib.loads(arquivo.read_text(encoding="utf-8"))
    modelos = {
        nome: Preco(m["provedor"], Decimal(m["entrada"]),
                    Decimal(m["cache_gravado"]),
                    Decimal(m["cache_lido"]), Decimal(m["saida"]),
                    Decimal(m["lote"]))
        for nome, m in bruto["modelos"].items()}
    busca = Decimal(bruto["ferramentas"]["busca_web"])
    return Tabela(bruto["consultado_em"], bruto["fontes"],
                  modelos, busca)
