"""As empresas clientes: configuração, plano e chaves de acesso.

A configuração de cada empresa passa pela conferência do
capítulo 21 (empresa cujos dados não podem sair não tem rota de
nuvem). A empresa de uma requisição vem da chave, nunca do corpo.
"""
import hashlib
import json
import secrets
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import yaml
from cap21.empresas import Contexto, Empresa
from cap21.empresas import carregar as carregar_empresas

DADOS = Path(__file__).resolve().parents[2] / "dados"


@dataclass(frozen=True)
class Plano:
    mensal_brl: Decimal      # o que a empresa paga por mês
    orcamento_usd: Decimal   # teto de gasto com modelo; 0 = local
    por_minuto: int          # chamadas por minuto, somando tudo
    servicos: frozenset[str]  # rh, atendimento, erp


@dataclass(frozen=True)
class Inquilino:
    id: str
    empresa: Empresa
    base: str
    plano: Plano
    emails: frozenset[str]
    dominios: frozenset[str]
    atendimento: dict | None = None   # base e contatos

    @property
    def nome(self) -> str:
        return self.empresa.nome

    @property
    def rota(self) -> dict:
        return self.empresa.rotas[0]

    @property
    def na_nuvem(self) -> bool:
        return self.empresa.dados_podem_sair


def carregar(arquivo: Path = DADOS / "empresas.yaml"
             ) -> dict[str, Inquilino]:
    empresas = carregar_empresas(arquivo)       # confere as rotas
    bruto = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    return {id_: Inquilino(
        id_, empresas[id_], e["base"],
        Plano(Decimal(e["plano"]["mensal_brl"]),
              Decimal(e["plano"]["orcamento_usd"]),
              int(e["plano"]["por_minuto"]),
              frozenset(e["plano"]["servicos"])),
        frozenset(e["contatos"]["emails"]),
        frozenset(e["contatos"]["dominios"]),
        e.get("atendimento"))
        for id_, e in bruto.items()}


def _hash(chave: str) -> str:
    return hashlib.sha256(chave.encode()).hexdigest()


class Chaves:
    """Chaves de API por empresa. O arquivo guarda só o hash."""

    def __init__(self, arquivo: Path) -> None:
        self.arquivo = arquivo

    def _ler(self) -> dict:
        if not self.arquivo.exists():
            return {}
        return json.loads(self.arquivo.read_text())

    def emitir(self, empresa: str, usuario: str) -> str:
        chave = f"plt_{empresa}_" + secrets.token_urlsafe(24)
        tabela = self._ler()
        tabela[_hash(chave)] = {"empresa": empresa,
                                "usuario": usuario}
        self.arquivo.write_text(json.dumps(tabela, indent=2))
        return chave

    def contexto(self, chave: str) -> Contexto | None:
        linha = self._ler().get(_hash(chave))
        if linha is None:
            return None
        return Contexto(linha["empresa"], linha["usuario"])
