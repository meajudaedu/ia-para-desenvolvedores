"""Painel de consumo e custo: API somente leitura.

    DATABASE_URL=... PAINEL_CHAVE=... \\
        uv run uvicorn cap24.painel:app --port 8024
"""
import hmac
import os
from datetime import date
from decimal import Decimal

from fastapi import Depends, FastAPI, Header, HTTPException

from cap24 import consumo, viabilidade
from cap24.precos import carregar

QUATRO = Decimal("0.0001")


def usd(valor) -> str:
    return str(Decimal(valor or 0).quantize(QUATRO))


def unidades(func: list[dict]) -> dict[str, int]:
    """O que conta como unidade de trabalho em cada função."""
    u = {f["funcionalidade"]: f["processos"] for f in func}
    u["portal"] = next((f["chamadas"] for f in func
                        if f["funcionalidade"] == "portal"), 0)
    return u


def criar_app(url: str, chave: str) -> FastAPI:
    app = FastAPI(title="Painel de custos da Aurora")
    con = consumo.conectar(url)
    tabela = carregar()
    neg = viabilidade.carregar_negocio()

    def autorizado(authorization: str = Header("")) -> None:
        dada = authorization.removeprefix("Bearer ")
        if not hmac.compare_digest(dada.encode(), chave.encode()):
            raise HTTPException(401, "chave inválida")

    def q(sql, de, ate, empresa=None):
        return consumo.consultar(con, sql, de, ate, empresa)

    @app.get("/saude")
    def saude():
        con.execute("SELECT 1")
        return {"status": "ok"}

    @app.get("/precos", dependencies=[Depends(autorizado)])
    def precos():
        return {"consultado_em": tabela.consultado_em,
                "fontes": tabela.fontes,
                "vencida": tabela.vencida(date.today())}

    @app.get("/custos", dependencies=[Depends(autorizado)])
    def custos(de: date, ate: date):
        saida = []
        for e in q(consumo.POR_EMPRESA, de, ate):
            saida.append({
                "empresa": e["empresa"],
                "chamadas": e["chamadas"],
                "usuarios": e["usuarios"],
                "custo_usd": usd(e["custo"]),
                "por_usuario_usd": usd(viabilidade.por(
                    e["custo"], e["usuarios"])),
                "economia_cache_usd": usd(
                    e["sem_cache"] - e["custo"])})
        return saida

    @app.get("/custos/{empresa}/{visao}",
             dependencies=[Depends(autorizado)])
    def detalhe(empresa: str, visao: str, de: date, ate: date):
        sql = {"usuarios": consumo.POR_USUARIO,
               "funcionalidades": consumo.POR_FUNCIONALIDADE,
               "dias": consumo.POR_DIA}.get(visao)
        if sql is None:
            raise HTTPException(404, "visão desconhecida")
        linhas = q(sql, de, ate, empresa)
        for ln in linhas:
            for k in ("custo", "por_processo"):
                if k in ln:
                    ln[k] = usd(ln[k])
        return linhas

    @app.get("/viabilidade", dependencies=[Depends(autorizado)])
    def viab(de: date, ate: date):
        func = q(consumo.POR_FUNCIONALIDADE, de, ate, "aurora")
        res = viabilidade.avaliar(
            neg, q(consumo.POR_EMPRESA, de, ate), unidades(func))
        return [{"empresa": r.empresa,
                 "custo_brl": round(r.total_brl, 2),
                 "receita_brl": round(r.receita_brl, 2),
                 "margem_brl": round(r.margem_brl, 2),
                 "retorno": round(r.retorno, 2)} for r in res]

    return app


if "PAINEL_CHAVE" in os.environ:
    app = criar_app(os.environ["DATABASE_URL"],
                    os.environ["PAINEL_CHAVE"])
