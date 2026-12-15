"""Exportação em JSON e webhook para o sistema externo.

Vai para fora o que está pronto: lançado ou conciliado sem
revisão, ou aprovado por uma pessoa. Cada envio leva assinatura
HMAC (o mesmo formato do capítulo 16) e Idempotency-Key, o hash
do arquivo: se a resposta se perder e o envio repetir, o
receptor reconhece a chave e não lança duas vezes.
"""
import hashlib
import hmac
import json
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx

PRONTOS = """
SELECT d.* FROM documentos d LEFT JOIN envios e
  ON e.documento_id = d.id
WHERE d.situacao IN ('automatico', 'aprovado')
  AND d.destino IN ('lancar', 'conciliar')
  AND e.enviado_em IS NULL AND COALESCE(e.desistiu, 0) = 0
ORDER BY d.id
"""


def assinatura(segredo: bytes, ts: str, corpo: bytes) -> str:
    msg = ts.encode() + b"." + corpo
    return "sha256=" + hmac.new(segredo, msg,
                                hashlib.sha256).hexdigest()


def carga(d: sqlite3.Row) -> dict:
    return {"documento": d["id"], "arquivo": d["arquivo"],
            "destino": d["destino"], "situacao": d["situacao"],
            "revisor": d["revisor"],
            "campos": json.loads(d["final"])}


def exportar(con: sqlite3.Connection) -> list[dict]:
    """Tudo o que está pronto, enviado ou não, em JSON."""
    return [carga(d) for d in con.execute(
        "SELECT * FROM documentos WHERE situacao IN"
        " ('automatico', 'aprovado') AND destino IN"
        " ('lancar', 'conciliar') ORDER BY id")]


@dataclass
class ResumoDoEnvio:
    enviados: list[int] = field(default_factory=list)
    falharam: list[int] = field(default_factory=list)
    desistiu: list[int] = field(default_factory=list)


def enviar(con: sqlite3.Connection, url: str, segredo: bytes,
           cliente: httpx.Client, max_tentativas: int = 5,
           relogio=time.time) -> ResumoDoEnvio:
    resumo = ResumoDoEnvio()
    for d in con.execute(PRONTOS).fetchall():
        corpo = json.dumps(carga(d),
                           ensure_ascii=False).encode()
        ts = str(int(relogio()))
        cabecalhos = {
            "Content-Type": "application/json",
            "X-Aurora-Timestamp": ts,
            "X-Aurora-Assinatura": assinatura(segredo, ts, corpo),
            "Idempotency-Key": d["sha256"]}
        try:
            r = cliente.post(url, content=corpo,
                             headers=cabecalhos, timeout=10)
            erro = (None if r.is_success
                    else f"HTTP {r.status_code}")
        except httpx.HTTPError as e:
            erro = type(e).__name__
        _registrar(con, d["id"], erro, max_tentativas, resumo)
    con.commit()
    return resumo


def _registrar(con, id_, erro, max_tentativas, resumo) -> None:
    con.execute("INSERT OR IGNORE INTO envios (documento_id)"
                " VALUES (?)", (id_,))
    if erro is None:
        agora = datetime.now(UTC).isoformat(timespec="seconds")
        con.execute("UPDATE envios SET tentativas = tentativas + 1,"
                    " enviado_em = ?, ultimo_erro = NULL WHERE"
                    " documento_id = ?", (agora, id_))
        resumo.enviados.append(id_)
        return
    con.execute("UPDATE envios SET tentativas = tentativas + 1,"
                " ultimo_erro = ?, desistiu = (tentativas + 1 >= ?)"
                " WHERE documento_id = ?", (erro, max_tentativas, id_))
    (tentativas,) = con.execute(
        "SELECT tentativas FROM envios WHERE documento_id = ?",
        (id_,)).fetchone()
    (resumo.desistiu if tentativas >= max_tentativas
     else resumo.falharam).append(id_)
