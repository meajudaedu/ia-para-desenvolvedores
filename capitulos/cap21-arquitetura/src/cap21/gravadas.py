"""Textos gravados do capítulo 10, escolhidos pelo assunto.

Escritos à mão para testar o arnês; não são saídas de modelo.
"""
from pathlib import Path

import yaml
from cap10.extrator import PROMPT
from cap07.biblioteca import PASTA

CAP10 = (Path(__file__).resolve().parents[3]
         / "cap10-respostas-estruturadas" / "dados")


def textos():
    """Função e-mail -> texto, com fila própria por assunto."""
    arquivo = PASTA / "extrair-pedido" / "gravacoes" / "v1.yaml"
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    assert dados["prompt_sha256"] == PROMPT.sha256
    filas = {c["assunto"]: list(c["respostas"])
             for c in dados["casos"]}

    def texto(email: str) -> str:
        for assunto, fila in filas.items():
            if f"Subject: {assunto}\n" in email and fila:
                return fila[0] if len(fila) == 1 else fila.pop(0)
        raise KeyError("sem gravação para este e-mail")
    return texto


def emails() -> dict[str, str]:
    return {a.stem: a.read_text(encoding="utf-8")
            for a in sorted((CAP10 / "emails").glob("*.eml"))}


def remetentes() -> dict[str, int]:
    return yaml.safe_load(
        (CAP10 / "remetentes.yaml").read_text(encoding="utf-8"))
