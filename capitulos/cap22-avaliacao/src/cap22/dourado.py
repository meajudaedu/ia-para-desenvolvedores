"""O conjunto dourado: perguntas, decisão esperada e fatos."""
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DADOS = Path(__file__).resolve().parents[2] / "dados"


@dataclass(frozen=True)
class Item:
    id: str
    pergunta: str
    perfil: str
    tipo: str          # respondivel, fora ou restrita
    esperados: list[str] = field(default_factory=list)
    fatos: list[str] = field(default_factory=list)

    @property
    def deve_responder(self) -> bool:
        return self.tipo == "respondivel"


def carregar(arquivo: Path = DADOS / "dourado.yaml"
             ) -> list[Item]:
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    return [Item(**d) for d in dados]
