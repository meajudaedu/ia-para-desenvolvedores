"""A API da plataforma. A empresa vem da chave, nunca do corpo."""
import hmac

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .inquilinos import Chaves
from .plataforma import Plataforma, Recusada


class Pergunta(BaseModel):
    # Campo a mais (como "empresa") é ignorado, não obedecido.
    model_config = ConfigDict(extra="ignore")
    pergunta: str = Field(min_length=3, max_length=500)


def _chave(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "mande a chave em Authorization")
    return authorization.removeprefix("Bearer ")


def criar_app(plataforma: Plataforma, chaves: Chaves,
              chave_admin: str) -> FastAPI:
    app = FastAPI(title="Plataforma Aurora",
                  version=plataforma.versao)

    def empresa(authorization: str | None = Header(None)):
        ctx = chaves.contexto(_chave(authorization))
        if ctx is None:
            raise HTTPException(401, "chave inválida")
        return ctx

    def admin(authorization: str | None = Header(None)):
        if not hmac.compare_digest(_chave(authorization),
                                   chave_admin):
            raise HTTPException(403, "só o administrador")

    @app.post("/v1/perguntar")
    def perguntar(p: Pergunta, ctx=Depends(empresa)):
        try:
            r = plataforma.perguntar(ctx, p.pergunta)
        except Recusada as e:
            raise HTTPException(e.status, e.motivo)
        return {"resposta": r.texto, "situacao": r.situacao,
                "fontes": r.fontes}

    @app.get("/v1/uso")
    def uso(mes: str, ctx=Depends(empresa)):
        linhas = plataforma.consumo.resumo(mes, ctx.empresa)
        return [{**l, "custo_usd": str(l["custo_usd"])}
                for l in linhas]

    @app.get("/admin/painel", dependencies=[Depends(admin)])
    def painel(mes: str):
        return [{k: str(v) if not isinstance(v, (int, str)) else v
                 for k, v in linha.items()}
                for linha in plataforma.painel(mes)]

    @app.get("/vivo")
    def vivo():
        return {"status": "ok"}

    @app.get("/saude")
    def saude():
        """Pronta para atender: base de cada empresa carregada e
        consumo gravável."""
        plataforma.consumo.gasto("-", "0000-00")
        return {"status": "ok",
                "empresas": sorted(plataforma.assistentes)}

    @app.get("/versao")
    def versao():
        return {"versao": plataforma.versao,
                "prompt": f"responder-empresa v"
                          f"{plataforma.versao_prompt}"}

    return app
