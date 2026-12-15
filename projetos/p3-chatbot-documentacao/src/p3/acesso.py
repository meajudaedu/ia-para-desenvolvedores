"""Quem pode ler o quê: perfis, usuários e a conferência final.

O filtro de público fica na consulta (capítulo 14). A conferência
daqui é a segunda trava: antes de montar o prompt, cada pedaço
recuperado passa de novo pela regra. Se um defeito na busca
deixar passar um pedaço restrito, ele para aqui.
"""
from dataclasses import dataclass
from pathlib import Path

import yaml

DADOS = Path(__file__).resolve().parents[2] / "dados"

PERFIS = {"colaborador": ("todos",),
          "gestor": ("todos", "gestores")}


class AcessoNegado(Exception):
    """Um pedaço restrito chegou até onde não podia."""


@dataclass(frozen=True)
class Usuario:
    login: str
    nome: str
    perfil: str
    papeis: tuple[str, ...] = ()


def publicos(perfil: str) -> tuple[str, ...]:
    return PERFIS[perfil]       # perfil desconhecido: KeyError


def conferir(pedacos, perfil: str) -> None:
    permitidos = publicos(perfil)
    for p in pedacos:
        if p.publico not in permitidos:
            raise AcessoNegado(f"{p.id} ({p.publico}) para "
                               f"o perfil {perfil}")


def usuarios(arquivo: Path = DADOS / "usuarios.yaml"
             ) -> dict[str, Usuario]:
    """Token -> usuário. Em produção, quem diz o perfil é o login
    da empresa (SSO), nunca um campo que o cliente manda."""
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    return {d["token"]: Usuario(d["login"], d["nome"], d["perfil"],
                                tuple(d.get("papeis", [])))
            for d in dados}
