"""API da triagem: o webhook do portal e os serviços do n8n.

    uv run uvicorn --factory cap16.api:do_ambiente --port 8016

O webhook só confere a assinatura, grava e responde 202. A
triagem acontece depois, no trabalhador.
"""
import hashlib
import hmac
import os
import time
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi import Request
from pydantic import BaseModel, Field, ValidationError

from .banco import ARQUIVO, abrir, receber
from .central import CentralLocal
from .classificador import Cascata
from .fila import contagem
from .regras import prioridade
from .triagem import abrir_revisao

JANELA = 300  # segundos de tolerância no carimbo de tempo


class ChamadoDoPortal(BaseModel):
    id_externo: str = Field(min_length=1, max_length=40)
    cliente: str = Field(max_length=120)
    texto: str = Field(min_length=1, max_length=4000)


class Texto(BaseModel):
    texto: str = Field(min_length=1, max_length=4000)


class Encaminhamento(BaseModel):
    fila: str
    prioridade: str


class Revisao(BaseModel):
    referencia: str
    texto: str
    sugestao: str | None = None
    prioridade: str = "media"


def assinatura(segredo: bytes, ts: str, corpo: bytes) -> str:
    msg = ts.encode() + b"." + corpo
    return "sha256=" + hmac.new(segredo, msg,
                                hashlib.sha256).hexdigest()


def criar_app(caminho: Path, segredo: bytes, token: str,
              cascata: Cascata, relogio=time.time) -> FastAPI:
    app = FastAPI(title="Triagem de chamados da Aurora")

    def conexao():
        con = abrir(caminho)
        try:
            yield con
        finally:
            con.close()

    def autorizado(authorization: str = Header(default="")):
        if not hmac.compare_digest(authorization,
                                   f"Bearer {token}"):
            raise HTTPException(401, "token inválido")

    @app.post("/webhooks/portal/chamados", status_code=202)
    async def webhook(request: Request,
                      x_aurora_timestamp: str = Header(),
                      x_aurora_assinatura: str = Header()):
        corpo = await request.body()
        agora = relogio()
        try:
            atraso = abs(agora - int(x_aurora_timestamp))
        except ValueError:
            raise HTTPException(401, "carimbo inválido")
        if atraso > JANELA:
            raise HTTPException(401, "carimbo fora da janela")
        esperada = assinatura(segredo, x_aurora_timestamp, corpo)
        if not hmac.compare_digest(esperada, x_aurora_assinatura):
            raise HTTPException(401, "assinatura inválida")
        try:
            c = ChamadoDoPortal.model_validate_json(corpo)
        except ValidationError as e:
            raise HTTPException(422, e.errors(include_url=False))
        con = abrir(caminho)
        try:
            n, dup = receber(con, "portal", c.id_externo,
                             c.cliente, c.texto, agora)
        finally:
            con.close()
        return {"chamado": n, "duplicado": dup}

    @app.post("/triagem", dependencies=[Depends(autorizado)])
    def triar(t: Texto):
        d = cascata.decidir(t.texto)
        return {"fila": d.fila,
                "confianca": round(d.confianca, 3),
                "origem": d.origem,
                "prioridade": prioridade(t.texto),
                "destino": "automatico" if d.automatico
                else "revisao"}

    @app.post("/central/encaminhamentos",
              dependencies=[Depends(autorizado)])
    def encaminhar(e: Encaminhamento,
                   idempotency_key: str = Header(min_length=1),
                   con=Depends(conexao)):
        novo = CentralLocal(con).encaminhar(
            idempotency_key, e.fila, e.prioridade, relogio())
        return {"chave": idempotency_key, "novo": novo}

    @app.post("/revisoes", status_code=202,
              dependencies=[Depends(autorizado)])
    def revisao(r: Revisao, con=Depends(conexao)):
        abrir_revisao(con, r.referencia, r.texto, r.sugestao,
                      r.prioridade)
        return {"referencia": r.referencia}

    @app.get("/situacao", dependencies=[Depends(autorizado)])
    def situacao(con=Depends(conexao)):
        def um(sql):
            return con.execute(sql).fetchone()[0]
        return {
            "tarefas": contagem(con),
            "encaminhados": um("SELECT count(*)"
                               " FROM encaminhamentos"),
            "revisoes_abertas": um(
                "SELECT count(*) FROM revisoes"
                " WHERE situacao = 'aberta'"),
        }

    return app


def do_ambiente() -> FastAPI:
    from .trabalhador import montar_cascata
    segredo = os.environ["AURORA_WEBHOOK_SEGREDO"].encode()
    token = os.environ["AURORA_TRIAGEM_TOKEN"]
    cascata = montar_cascata(False)
    return criar_app(ARQUIVO, segredo, token, cascata)
