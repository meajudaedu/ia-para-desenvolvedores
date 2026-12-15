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


class Chamado(BaseModel):
    model_config = ConfigDict(extra="ignore")
    referencia: str = Field(min_length=1, max_length=40)
    cliente: str = Field(min_length=2, max_length=120)
    texto: str = Field(min_length=3, max_length=2000)


class Aprovacao(BaseModel):
    # Quem aprova vem da chave; "por" no corpo é ignorado.
    model_config = ConfigDict(extra="ignore")
    texto: str | None = Field(None, max_length=2000)


class PedidoErp(BaseModel):
    model_config = ConfigDict(extra="ignore")
    pedido: str = Field(min_length=3, max_length=500)
    confirmar: bool = False


def _chave(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "mande a chave em Authorization")
    return authorization.removeprefix("Bearer ")


def _ou_http(funcao, *args):
    try:
        return funcao(*args)
    except Recusada as e:
        raise HTTPException(e.status, e.motivo)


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
        r = _ou_http(plataforma.perguntar, ctx, p.pergunta)
        return {"resposta": r.texto, "situacao": r.situacao,
                "fontes": r.fontes}

    @app.post("/v1/atendimento/chamados", status_code=202)
    def chamado(c: Chamado, ctx=Depends(empresa)):
        """Grava e devolve na hora; o rascunho sai pela fila."""
        id_, novo = _ou_http(plataforma.receber_chamado, ctx,
                             c.referencia, c.cliente, c.texto)
        return {"chamado": id_, "novo": novo}

    @app.get("/v1/atendimento/chamados")
    def chamados(ctx=Depends(empresa)):
        _ou_http(plataforma.entrar, ctx.empresa, "atendimento")
        return plataforma.atendimento.listar(ctx.empresa)

    @app.post("/v1/atendimento/chamados/{id_}/aprovar")
    def aprovar(id_: int, a: Aprovacao, ctx=Depends(empresa)):
        _ou_http(plataforma.entrar, ctx.empresa, "atendimento")
        texto = _ou_http(plataforma.atendimento.aprovar,
                         ctx.empresa, id_, ctx.usuario, a.texto)
        return {"enviado": texto, "aprovado_por": ctx.usuario}

    @app.post("/v1/erp/conversar")
    def conversar(p: PedidoErp, ctx=Depends(empresa)):
        return _ou_http(plataforma.conversar_erp, ctx, p.pedido,
                        p.confirmar)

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

    @app.get("/admin/servicos", dependencies=[Depends(admin)])
    def servicos(mes: str):
        return [{**l, "custo_usd": str(l["custo_usd"])}
                for l in plataforma.consumo.por_servico(mes)]

    @app.get("/vivo")
    def vivo():
        return {"status": "ok"}

    @app.get("/saude")
    def saude():
        """Pronta para atender: bases carregadas e banco no ar."""
        plataforma.consumo.gasto("aurora", "0000-00")
        return {"status": "ok",
                "empresas": sorted(plataforma.inquilinos)}

    @app.get("/versao")
    def versao():
        return {"versao": plataforma.versao,
                "prompt": f"responder-empresa v"
                          f"{plataforma.versao_prompt}"}

    return app
