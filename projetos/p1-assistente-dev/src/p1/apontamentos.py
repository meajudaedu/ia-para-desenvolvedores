"""O que o assistente tem a dizer sobre uma branch.

Três fontes, com pesos diferentes:
  regra    verificação determinística; é a única que bloqueia
  modelo   comentário do revisor com IA; vira ponto de atenção
  teste    teste sugerido pelo modelo e executado de verdade
"""
from dataclasses import dataclass
from typing import Literal

Fonte = Literal["regra", "modelo", "teste"]
Nivel = Literal["bloqueia", "atencao", "info"]


@dataclass
class Apontamento:
    fonte: Fonte
    nivel: Nivel
    tipo: str            # identificador estável: segredo, sql...
    arquivo: str
    linha: int | None
    texto: str
    sugestao: str = ""
    tambem_por: str = ""  # outra fonte que apontou o mesmo

    @property
    def onde(self) -> str:
        return f"{self.arquivo}:{self.linha}" if self.linha else (
            self.arquivo or "branch")


def juntar(lista: list[Apontamento]) -> list[Apontamento]:
    """Uma linha apontada por regra e por modelo vira uma só.

    Fica a da regra, que é determinística, com a anotação de
    que o modelo também viu.
    """
    da_regra: dict[tuple[str, int], Apontamento] = {}
    saida = []
    for a in sorted(lista, key=lambda a: a.fonte != "regra"):
        chave = (a.arquivo, a.linha)
        if a.fonte != "regra" and chave in da_regra:
            da_regra[chave].tambem_por = a.fonte
            continue
        if a.fonte == "regra" and a.linha:
            da_regra[chave] = a
        saida.append(a)
    return saida
