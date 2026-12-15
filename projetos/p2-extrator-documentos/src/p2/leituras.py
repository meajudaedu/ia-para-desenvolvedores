"""O "modelo" do projeto sem chave de API.

As leituras de dados/leituras.yaml foram escritas à mão a partir
do gabarito, com erros plantados (campo `origem`). Uma leitura
gravada de um modelo real (campo `resposta`) tem preferência.
"""
import json
from datetime import date
from pathlib import Path

import yaml
from aurora_ia import ProvedorSimulado
from cap12.empresas import formatar

from .conjunto import DADOS, carregar

CAMPOS = ("tipo", "legibilidade", "emitente", "emitente_cnpj",
          "destinatario_cnpj", "numero", "data", "vencimento",
          "valor", "chave_acesso", "linha_digitavel", "observacoes")


def _impresso(verdade: dict) -> dict:
    """Os campos como aparecem no papel (CNPJ com pontuação...)."""
    d = {c: verdade.get(c) for c in CAMPOS}
    for c in ("emitente_cnpj", "destinatario_cnpj"):
        if d[c]:
            d[c] = formatar(d[c])
    if d["numero"]:
        d["numero"] = f"{int(d['numero']):09,d}".replace(",", ".")
    return d | {"legibilidade": "boa", "observacoes": []}


def leitura(verdade: dict, erros: dict) -> str:
    d = _impresso(verdade) | erros
    for c in ("data", "vencimento"):
        if isinstance(d[c], date):
            d[c] = d[c].isoformat()
    return json.dumps(d, ensure_ascii=False)


def respostas(arquivo: Path = DADOS / "leituras.yaml"
              ) -> dict[str, str]:
    """O JSON que o "modelo" devolve para cada documento."""
    gravadas = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    saida = {}
    for doc in carregar():
        item = gravadas["leituras"].get(doc["arquivo"], {})
        saida[doc["arquivo"]] = item.get("resposta") or \
            leitura(doc["verdade"], item)
    return saida


def provedor(arquivo: Path = DADOS / "leituras.yaml"):
    textos = respostas(arquivo)

    def responder(mensagens) -> str:
        nome = mensagens[1].anexos[0].nome
        if nome not in textos:
            raise KeyError(f"sem leitura para {nome}")
        return textos[nome]
    return ProvedorSimulado(responder)
