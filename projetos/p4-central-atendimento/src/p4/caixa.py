"""Leitura da caixa de e-mail do atendimento.

Cada mensagem vira um chamado pela mesma porta do webhook
(banco.receber do capítulo 16), com o Message-ID como chave: ler
a caixa duas vezes, ou depois de uma queda no meio, não duplica
nada. O cliente vem do cadastro de contatos, nunca do texto do
e-mail; remetente desconhecido entra como chamado, sem cliente.
"""
import sqlite3
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from pathlib import Path

import yaml
from cap16.banco import receber

DADOS = Path(__file__).resolve().parents[2] / "dados"
DESCONHECIDO = "desconhecido"


def contatos(arquivo: Path = DADOS / "contatos.yaml"
             ) -> dict[str, int]:
    return yaml.safe_load(arquivo.read_text(encoding="utf-8"))


def ler_caixa(con: sqlite3.Connection, pasta: Path,
              nomes: dict[int, str], agora: float
              ) -> list[tuple[str, bool]]:
    """Registra cada .eml. Devolve (Message-ID, duplicado)."""
    cadastro = contatos()
    lidos = []
    for arquivo in sorted(pasta.glob("*.eml")):
        msg = BytesParser(policy=policy.default).parsebytes(
            arquivo.read_bytes())
        de = parseaddr(msg["From"])[1].lower()
        cliente_id = cadastro.get(de)
        cliente = (nomes[cliente_id] if cliente_id
                   else f"{DESCONHECIDO} <{de}>")
        texto = (f"Assunto: {msg['Subject']}\n"
                 f"{msg.get_content().strip()}")
        _, dup = receber(con, "email", msg["Message-ID"],
                         cliente, texto, agora)
        lidos.append((msg["Message-ID"], dup))
    return lidos
