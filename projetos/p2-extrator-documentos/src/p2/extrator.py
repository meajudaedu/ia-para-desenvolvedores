"""Do arquivo ao registro: triagem do capítulo 12 e as regras
que só fazem sentido com a base da empresa (fornecedor cadastrado
e documento repetido).

  automatico  lançar ou conciliar sem ninguém tocar
  pendente    vai para a tela de revisão
  encaminhado não é documento financeiro; segue para uma pessoa
"""
import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml
from cap12.triagem import triar
from cap12.validadores import limpar_cnpj

from .conjunto import DADOS

FORNECEDORES = yaml.safe_load(
    (DADOS / "fornecedores.yaml").read_text(encoding="utf-8"))
SITUACAO = {"lancar": "automatico", "conciliar": "automatico",
            "revisao": "pendente", "encaminhar": "encaminhado"}


@dataclass
class Registro:
    id: int
    arquivo: str
    destino: str
    motivos: list[str]
    novo: bool          # False: o arquivo já tinha chegado


def identificador(lido: dict) -> str | None:
    """O que torna o documento único, seja qual for o arquivo."""
    if lido.get("chave_acesso"):
        return re.sub(r"\s", "", lido["chave_acesso"]).upper()
    if lido.get("linha_digitavel"):
        return re.sub(r"\D", "", lido["linha_digitavel"])
    return None


def regras_da_empresa(con: sqlite3.Connection, lido: dict,
                      ident: str | None) -> list[str]:
    motivos = []
    if lido["tipo"] in ("nota_fiscal", "boleto"):
        cnpj = limpar_cnpj(lido.get("emitente_cnpj") or "")
        if cnpj not in FORNECEDORES:
            motivos.append("emitente não é fornecedor "
                           "cadastrado")
    if ident:
        igual = con.execute(
            "SELECT id, arquivo FROM documentos"
            " WHERE identificador = ?"
            " AND situacao != 'rejeitado'", (ident,)).fetchone()
        if igual:
            motivos.append(f"mesmo documento que o nº "
                           f"{igual['id']} ({igual['arquivo']})")
    return motivos


def processar(con: sqlite3.Connection, caminho: Path, provedor,
              modelo: str, hoje: date) -> Registro:
    sha = hashlib.sha256(caminho.read_bytes()).hexdigest()
    antigo = con.execute("SELECT id, destino, motivos FROM "
                         "documentos WHERE sha256 = ?",
                         (sha,)).fetchone()
    if antigo:                        # reenvio: nada de modelo
        return Registro(antigo["id"], caminho.name,
                        antigo["destino"],
                        json.loads(antigo["motivos"]), False)
    t = triar(caminho, provedor, modelo, hoje)
    lido = t.lido.model_dump(mode="json") if t.lido else None
    ident = identificador(lido) if lido else None
    destino, motivos = t.destino, list(t.motivos)
    if lido and destino != "encaminhar":
        if extra := regras_da_empresa(con, lido, ident):
            destino, motivos = "revisao", motivos + extra
    cur = con.execute(
        "INSERT INTO documentos (arquivo, caminho, sha256,"
        " identificador, tipo, destino, motivos, lido, final,"
        " situacao) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (caminho.name, str(caminho.resolve()), sha, ident,
         lido and lido["tipo"], destino,
         json.dumps(motivos, ensure_ascii=False),
         json.dumps(lido, ensure_ascii=False) if lido else None,
         json.dumps(lido, ensure_ascii=False)
         if SITUACAO[destino] == "automatico" else None,
         SITUACAO[destino]))
    con.commit()
    return Registro(cur.lastrowid, caminho.name, destino, motivos,
                    True)
