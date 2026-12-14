"""Configuração da API intermediária, lida do ambiente."""
import os
import tomllib
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from aurora_ia import Preco

GRATIS = Preco(Decimal(0), Decimal(0))


@dataclass(frozen=True)
class Config:
    modelo: str = "simulado-1"
    max_tokens: int = 800
    orcamento_diario: Decimal = Decimal("1.00")
    preco: Preco = GRATIS
    origens: tuple[str, ...] = ()
    tentativas: int = 3
    instrucoes: str = field(default=(
        "Você é o assistente comercial da Distribuidora "
        "Aurora. Responda em português, em até cinco "
        "frases, e diga quando não souber."))


def ler_preco(arquivo: Path, modelo: str) -> Preco:
    dados = tomllib.loads(arquivo.read_text())
    p = dados["modelos"][modelo]
    return Preco(*(Decimal(str(p[k]))
                   for k in ("entrada", "saida", "cache")))


def ler_config() -> Config:
    ambiente = os.environ
    modelo = ambiente.get("AURORA_MODELO", "simulado-1")
    precos = ambiente.get("AURORA_PRECOS")
    return Config(
        modelo=modelo,
        orcamento_diario=Decimal(ambiente.get(
            "AURORA_ORCAMENTO_DIARIO_USD", "1.00")),
        preco=ler_preco(Path(precos), modelo)
        if precos else GRATIS,
        origens=tuple(o for o in ambiente.get(
            "AURORA_ORIGENS", "").split(",") if o))
