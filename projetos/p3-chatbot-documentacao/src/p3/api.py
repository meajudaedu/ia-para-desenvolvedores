"""API do chatbot: perguntar, avaliar a resposta e ver lacunas.

uv run uvicorn p3.api:app  (usa trabalho/p3.sqlite)

Quem está perguntando vem do token, nunca do corpo do pedido: um
perfil escrito pelo cliente seria a forma mais curta de ler o que
é dos gestores. Cada um só vê as próprias conversas.
"""
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import banco
from .acesso import Usuario, usuarios
from .chatbot import Chatbot
from .lacunas import nao_uteis, sem_resposta


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=3, max_length=500)
    conversa: int | None = None


class Avaliacao(BaseModel):
    util: bool
    comentario: str = Field(default="", max_length=500)


def criar_app(bot: Chatbot) -> FastAPI:
    app = FastAPI(title="Chatbot do manual — Aurora")
    tokens = usuarios()

    def usuario(authorization: str = Header(default="")
                ) -> Usuario:
        token = authorization.removeprefix("Bearer ").strip()
        if token not in tokens:
            raise HTTPException(401, "token inválido")
        return tokens[token]

    def dono(ident: int, u: Usuario) -> None:
        c = banco.conversa(bot.con, ident)
        if c is None or c["login"] != u.login:
            raise HTTPException(404, "conversa não encontrada")

    @app.post("/perguntas")
    def perguntar(p: Pergunta, u: Usuario = Depends(usuario)):
        if p.conversa is not None:
            dono(p.conversa, u)
        t = bot.perguntar(u, p.pergunta, p.conversa)
        return {"conversa": t.conversa, "turno": t.turno,
                "resposta": t.texto, "situacao": t.situacao,
                "fontes": t.fontes}

    @app.post("/turnos/{turno}/avaliacao", status_code=204)
    def avaliar(turno: int, a: Avaliacao,
                u: Usuario = Depends(usuario)):
        linha = bot.con.execute(
            "SELECT conversa FROM turnos WHERE id = ?",
            (turno,)).fetchone()
        if linha is None:
            raise HTTPException(404, "turno não encontrado")
        dono(linha[0], u)
        banco.avaliar(bot.con, turno, a.util, a.comentario)

    @app.get("/lacunas")
    def lacunas(u: Usuario = Depends(usuario)):
        if "rh" not in u.papeis:
            raise HTTPException(403, "só o RH vê as lacunas")
        return {"sem_resposta": [x.__dict__ for x in
                                 sem_resposta(bot.con)],
                "nao_uteis": [{"pergunta": p, "comentario": c}
                              for p, c in nao_uteis(bot.con)]}

    return app


def _padrao() -> FastAPI:
    from .montagem import BANCO, criar_chatbot
    BANCO.parent.mkdir(exist_ok=True)
    return criar_app(criar_chatbot(str(BANCO)))


def __getattr__(nome: str):
    if nome == "app":      # só monta quando o uvicorn pede
        return _padrao()
    raise AttributeError(nome)
