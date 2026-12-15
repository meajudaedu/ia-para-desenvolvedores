"""O conjunto de teste: 30 documentos e o gabarito de cada um."""
from datetime import date
from pathlib import Path

import yaml

DADOS = Path(__file__).resolve().parents[2] / "dados"
HOJE = date(2026, 12, 15)   # data fixa dos exemplos


def carregar() -> list[dict]:
    return yaml.safe_load(
        (DADOS / "conjunto.yaml").read_text(encoding="utf-8"))
