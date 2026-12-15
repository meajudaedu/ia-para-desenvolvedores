"""Fórmulas de custo e de retorno.

Custo variável vem do registro de consumo (tokens, embeddings e
ferramentas). Custo fixo vem de negocio.toml: o compartilhado é
rateado pela participação de cada empresa nas chamadas, e o
dedicado vai inteiro para a empresa dona dele.
"""
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from cap24.precos import DADOS, MILHAO, Preco
ZERO = Decimal(0)


def por(total: Decimal, unidades: int) -> Decimal:
    """Custo por unidade: requisição, usuário, documento..."""
    return total / unidades if unidades else ZERO


def estimar_mensal(preco: Preco, chamadas_dia: int, dias: int,
                   entrada: int, saida: int, cache_lido: int = 0
                   ) -> Decimal:
    """Estimativa antes de construir: média de tokens por
    chamada vezes o volume do mês."""
    uma = (entrada * preco.entrada + saida * preco.saida
           + cache_lido * preco.cache_lido) / MILHAO
    return uma * chamadas_dia * dias


@dataclass(frozen=True)
class Resultado:
    empresa: str
    variavel_brl: Decimal
    fixo_brl: Decimal
    receita_brl: Decimal

    @property
    def total_brl(self) -> Decimal:
        return self.variavel_brl + self.fixo_brl

    @property
    def margem_brl(self) -> Decimal:
        return self.receita_brl - self.total_brl

    @property
    def retorno(self) -> Decimal:
        """(ganho - custo) / custo; 1,0 = o real volta dobrado."""
        return self.margem_brl / self.total_brl


def carregar_negocio(arquivo: Path = DADOS / "negocio.toml"
                     ) -> dict:
    return tomllib.loads(arquivo.read_text(encoding="utf-8"))


def beneficio(neg: dict, empresa: str,
              unidades: dict[str, int]) -> Decimal:
    """Horas poupadas vezes o custo da hora."""
    regras = neg["beneficio"].get(empresa, {})
    hora = Decimal(regras.get("custo_hora", 0))
    minutos = sum(Decimal(regras.get(f, 0)) * n
                  for f, n in unidades.items())
    return minutos / 60 * hora


def avaliar(neg: dict, por_empresa: list[dict],
            unidades_aurora: dict[str, int]) -> list[Resultado]:
    cot = Decimal(neg["cotacao_usd_brl"])
    comp = sum(map(Decimal, neg["fixos"]["compartilhados"]
                   .values()))
    dedic = neg["fixos"]["dedicados"]
    chamadas = sum(e["chamadas"] for e in por_empresa)
    saida = []
    for e in por_empresa:
        nome = e["empresa"]
        fixo = comp * e["chamadas"] / chamadas
        fixo += Decimal(dedic.get(nome, 0))
        if nome in neg["mensalidade"]:
            receita = Decimal(neg["mensalidade"][nome])
        else:
            receita = beneficio(neg, nome, unidades_aurora)
        saida.append(Resultado(nome, e["custo"] * cot,
                               fixo, receita))
    return saida
