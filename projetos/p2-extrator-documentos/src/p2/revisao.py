"""Tela de revisão e API de exportação.

    uv run uvicorn --factory p2.revisao:do_ambiente --port 8020

A pessoa vê o documento ao lado dos campos lidos, corrige o que
for preciso e aprova ou rejeita. A correção passa de novo pela
conferência: se ainda houver motivo, aprovar exige justificativa.
Cada correção fica guardada ao lado da leitura original; é o
rótulo que mede o modelo depois (capítulo 22).

Sem login aqui: em produção, a tela fica atrás do login da
empresa e o revisor vem da sessão, não de um campo (capítulo 23).
"""
import json
import os
from html import escape
from pathlib import Path

from cap12.conferencia import conferir
from cap12.modelos import DocumentoLido
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.responses import RedirectResponse
from pydantic import ValidationError

from . import banco
from .conjunto import HOJE

EDITAVEIS = ("tipo", "emitente", "emitente_cnpj",
             "destinatario_cnpj", "numero", "data", "vencimento",
             "valor", "chave_acesso", "linha_digitavel")
DESTINO_FINAL = {"nota_fiscal": "lancar", "boleto": "lancar",
                 "comprovante": "conciliar"}


def corrigir(lido: dict | None, campos: dict) -> DocumentoLido:
    base = lido or {"legibilidade": "boa", "observacoes": []}
    novo = base | {c: (campos.get(c) or None) for c in EDITAVEIS}
    novo["legibilidade"] = "boa"    # uma pessoa leu
    return DocumentoLido.model_validate(novo)


def _pagina(titulo: str, corpo: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
        f"<title>{escape(titulo)}</title><body>"
        f"<h1>{escape(titulo)}</h1>{corpo}</body></html>")


def criar_app(caminho_banco: Path | str) -> FastAPI:
    app = FastAPI(title="Revisão de documentos da Aurora")
    con = banco.abrir(caminho_banco)

    def carregar(id_: int) -> dict:
        d = banco.documento(con, id_)
        if d is None:
            raise HTTPException(404, "documento não encontrado")
        return d

    @app.get("/", response_class=HTMLResponse)
    def fila():
        itens = "".join(
            f"<li><a href='/documentos/{d['id']}'>"
            f"{escape(d['arquivo'])}</a>: "
            f"{escape('; '.join(d['motivos']))}</li>"
            for d in banco.listar(con, "pendente"))
        return _pagina("Documentos para revisar",
                       f"<ul>{itens}</ul>" if itens
                       else "<p>Nada pendente.</p>")

    @app.get("/documentos/{id_}/arquivo")
    def arquivo(id_: int):
        return FileResponse(carregar(id_)["caminho"])

    @app.get("/documentos/{id_}", response_class=HTMLResponse)
    def detalhe(id_: int):
        d = carregar(id_)
        lido = d["lido"] or {}
        campos = "".join(
            f"<label>{c} <input name='{c}' value='"
            f"{escape(str(lido.get(c) or ''))}'></label><br>"
            for c in EDITAVEIS)
        obs = "".join(f"<li>{escape(o)}</li>"
                      for o in lido.get("observacoes", []))
        visual = (f"<embed src='/documentos/{id_}/arquivo' "
                  f"width='600' height='420'>")
        return _pagina(d["arquivo"], (
            f"<p>Motivos: {escape('; '.join(d['motivos']))}</p>"
            f"<ul>{obs}</ul>{visual}"
            f"<form method='post' action='/documentos/{id_}/aprovar'>"
            f"{campos}<label>revisor <input name='revisor' required>"
            f"</label><br><label>justificativa <input "
            f"name='justificativa'></label><br>"
            f"<button>Aprovar</button> <button formaction="
            f"'/documentos/{id_}/rejeitar'>Rejeitar</button></form>"))

    @app.post("/documentos/{id_}/aprovar")
    async def aprovar(id_: int, request: Request,
                      revisor: str = Form(min_length=2),
                      justificativa: str = Form("")):
        d = carregar(id_)
        if d["situacao"] != "pendente":
            raise HTTPException(409, "documento já revisado")
        form = await request.form()
        try:
            doc = corrigir(d["lido"], dict(form))
        except ValidationError as e:
            raise HTTPException(
                422, f"campo inválido: {e}") from e
        destino, motivos = conferir(doc, HOJE)
        if doc.tipo == "outro":
            raise HTTPException(
                422, "documento que não é nota, boleto nem "
                "comprovante não vai para o ERP; rejeite")
        if motivos and not justificativa.strip():
            raise HTTPException(
                422, "a conferência ainda aponta: "
                + "; ".join(motivos) + ". Corrija ou justifique.")
        final = doc.model_dump(mode="json")
        con.execute(
            "UPDATE documentos SET situacao = 'aprovado', destino"
            " = ?, final = ?, revisor = ?, justificativa = ?"
            " WHERE id = ?",
            (DESTINO_FINAL[doc.tipo],
             json.dumps(final, ensure_ascii=False), revisor,
             justificativa or None, id_))
        con.commit()
        return RedirectResponse("/", status_code=303)

    @app.post("/documentos/{id_}/rejeitar")
    def rejeitar(id_: int, revisor: str = Form(min_length=2),
                 justificativa: str = Form(min_length=3)):
        if carregar(id_)["situacao"] != "pendente":
            raise HTTPException(409, "documento já revisado")
        con.execute("UPDATE documentos SET situacao = 'rejeitado',"
                    " revisor = ?, justificativa = ? WHERE id = ?",
                    (revisor, justificativa, id_))
        con.commit()
        return RedirectResponse("/", status_code=303)

    @app.get("/api/documentos")
    def exportar(situacao: str | None = None):
        return banco.listar(con, situacao)

    return app


def do_ambiente() -> FastAPI:
    return criar_app(os.environ.get("P2_BANCO",
                                    "trabalho/p2.sqlite"))
