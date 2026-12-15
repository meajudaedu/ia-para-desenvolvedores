"""Servidor MCP do ERP: autenticação, escopos e regras do cap11.

Os testes sobem o aplicativo ASGI dentro do processo (sem porta)
e conversam com ele pelo cliente oficial do SDK, como faria um
assistente. Nenhum teste usa modelo.
"""
import asyncio
import json

import httpx2
import pytest

from cap19.cliente import DESAFIOS, conectar, texto
from cap19.credenciais import Credenciais, _hash
from cap19.servidor import URL, criar_servidor
from cap19.servir import aplicacao

ENDERECO = f"{URL}/mcp"
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}}


@pytest.fixture
def ambiente(tmp_path):
    banco, tokens = tmp_path / "erp.sqlite", tmp_path / "t.json"
    _, cred = criar_servidor(str(banco), str(tokens))
    app = aplicacao(str(banco), str(tokens))
    emitir = lambda login, *escopos, **kw: cred.emitir(
        login, "teste", list(escopos), **kw)
    return app, emitir, cred, banco


def rodar(app, corrotina):
    async def tudo():
        async with app.router.lifespan_context(app):
            return await corrotina()
    return asyncio.run(tudo())


def http(app) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app),
        base_url=URL)


def sessao(app, token, **opcoes):
    return conectar(token, ENDERECO, http=http(app), **opcoes)


def test_lista_so_o_que_o_escopo_permite(ambiente):
    app, emitir, *_ = ambiente
    so_ler = emitir("marina", "erp:ler")
    tudo = emitir("marina", "erp:ler", "pedidos:solicitar")

    async def nomes(token):
        async with sessao(app, token) as c:
            return [t.name for t in (await c.list_tools()).tools]

    async def ambos():
        return await nomes(so_ler), await nomes(tudo)

    de_leitura, completo = rodar(app, ambos)
    assert "solicitar_pedido" not in de_leitura
    assert "solicitar_pedido" in completo


def test_sem_token_e_401_com_metadados(ambiente):
    app, *_ = ambiente

    async def pedir():
        async with http(app) as h:
            r = await h.post("/mcp", json={})
            m = await h.get(
                "/.well-known/oauth-protected-resource/mcp")
            return r, m.json()

    r, meta = rodar(app, pedir)
    assert r.status_code == 401
    assert "resource_metadata=" in r.headers["www-authenticate"]
    assert meta["resource"] == ENDERECO
    assert meta["scopes_supported"] == ["erp:ler"]


def test_token_de_outro_servidor_ou_vencido_e_recusado(ambiente):
    app, emitir, cred, _ = ambiente
    outro = Credenciais(cred.arquivo, "https://outro.exemplo/mcp")
    de_outro = outro.emitir("marina", "x", ["erp:ler"])
    vencido = emitir("marina", "erp:ler", dias=-1)

    async def status(token):
        async with http(app) as h:
            r = await h.post("/mcp", json={}, headers={
                "Authorization": f"Bearer {token}"})
            return r.status_code

    async def ambos():
        return await status(de_outro), await status(vencido)

    assert rodar(app, ambos) == (401, 401)


def test_arquivo_de_tokens_nao_guarda_o_token(ambiente):
    _, emitir, cred, _ = ambiente
    token = emitir("helena", "erp:ler")
    conteudo = cred.arquivo.read_text()
    assert token not in conteudo and _hash(token) in conteudo


def test_falta_de_escopo_e_403_insufficient_scope(ambiente):
    app, emitir, *_ = ambiente
    so_ler = emitir("marina", "erp:ler")

    async def pedir():
        async with sessao(app, so_ler) as c:
            await c.call_tool("solicitar_pedido", {
                "cliente_id": 1, "itens": []})

    DESAFIOS.clear()
    with pytest.raises(Exception):
        rodar(app, pedir)
    assert DESAFIOS[-1].startswith("HTTP 403")
    assert 'error="insufficient_scope"' in DESAFIOS[-1]
    assert 'scope="pedidos:solicitar"' in DESAFIOS[-1]


def test_cabecalho_mcp_name_diferente_do_corpo_e_recusado(
        ambiente):
    """Sem isso, mentir no cabeçalho passaria pelo porteiro."""
    app, emitir, *_ = ambiente
    so_ler = emitir("marina", "erp:ler")
    corpo = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "solicitar_pedido",
                        "arguments": {"cliente_id": 1,
                                      "itens": []},
                        "_meta": META}}

    async def pedir():
        async with http(app) as h:
            return await h.post("/mcp", json=corpo, headers={
                "Authorization": f"Bearer {so_ler}",
                "Accept": "application/json, text/event-stream",
                "Mcp-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "buscar_clientes"})

    r = rodar(app, pedir)
    assert r.status_code == 400
    assert r.json()["error"]["code"] == -32020


def test_cliente_antigo_cai_na_conferencia_da_ferramenta(
        ambiente):
    """No modo legado não há Mcp-Name; a ferramenta confere."""
    app, emitir, *_ = ambiente
    so_ler = emitir("marina", "erp:ler")

    async def pedir():
        async with sessao(app, so_ler, mode="legacy") as c:
            return await c.call_tool("solicitar_pedido", {
                "cliente_id": 1, "itens": [
                    {"sku": "LIM-001", "quantidade": 1}]})

    r = rodar(app, pedir)
    assert r.is_error
    assert "não tem o escopo pedidos:solicitar" in texto(r)


def test_vendedor_nao_ve_cliente_de_outro(ambiente):
    app, emitir, *_ = ambiente
    marina = emitir("marina", "erp:ler")

    async def pedir():
        async with sessao(app, marina) as c:
            meus = await c.call_tool("listar_pedidos",
                                     {"cliente_id": 1})
            alheio = await c.call_tool("listar_pedidos",
                                       {"cliente_id": 7})
            return meus, alheio

    meus, alheio = rodar(app, pedir)
    assert not meus.is_error and "101" in texto(meus)
    assert alheio.is_error
    assert "sem permissão para o cliente 7" in texto(alheio)


def test_recurso_de_pedido_respeita_a_carteira(ambiente):
    app, emitir, *_ = ambiente
    marina = emitir("marina", "erp:ler")

    async def pedir():
        async with sessao(app, marina) as c:
            meu = await c.read_resource("aurora://pedidos/101")
            try:
                await c.read_resource("aurora://pedidos/102")
            except Exception as e:
                return meu, str(e)
            return meu, ""

    meu, erro = rodar(app, pedir)
    assert json.loads(meu.contents[0].text)["cliente_id"] == 1
    assert "sem permissão para o cliente 7" in erro


def test_solicitar_registra_aprovacao_sem_criar_pedido(ambiente):
    import sqlite3
    app, emitir, _, banco = ambiente
    marina = emitir("marina", "erp:ler", "pedidos:solicitar")

    async def pedir():
        async with sessao(app, marina) as c:
            return await c.call_tool("solicitar_pedido", {
                "cliente_id": 1, "itens": [
                    {"sku": "LIM-001", "quantidade": 20}]})

    r = rodar(app, pedir)
    assert json.loads(texto(r))["situacao"] == \
        "aguardando aprovação"
    erp = sqlite3.connect(banco)
    total = erp.execute("SELECT count(*) FROM pedidos")
    assert total.fetchone()[0] == 10
    assert erp.execute(
        "SELECT pedido_por, situacao FROM aprovacoes"
    ).fetchall() == [("marina", "pendente")]
    assert erp.execute(
        "SELECT usuario, ferramenta FROM auditoria").fetchall() \
        == [("marina", "criar_pedido")]


def test_prompt_e_instrucoes_do_servidor(ambiente):
    app, emitir, *_ = ambiente
    marina = emitir("marina", "erp:ler")

    async def pedir():
        async with sessao(app, marina) as c:
            p = await c.get_prompt(
                "preparar_visita", {"cliente": "Hotel Serra"})
            return p, c.server_info, c.protocol_version

    p, info, versao = rodar(app, pedir)
    assert "Não registre pedido" in p.messages[0].content.text
    assert (info.name, versao) == ("erp-aurora", "2026-07-28")


def test_assistente_como_host_usa_so_o_que_o_servidor_publica(
        ambiente):
    from cap19.assistente import conversar
    from cap19.roteiros import PERGUNTA, provedor_de_roteiro
    app, emitir, *_ = ambiente
    tudo = emitir("marina", "erp:ler", "pedidos:solicitar")
    so_ler = emitir("marina", "erp:ler")

    async def duas():
        respostas = []
        for token in (tudo, so_ler):
            async with sessao(app, token) as c:
                respostas.append(await conversar(
                    PERGUNTA, provedor_de_roteiro(), c))
        return respostas

    com_escopo, sem_escopo = rodar(app, duas)
    assert "aprovação de um gerente (nº 1)" in com_escopo
    assert "não tem permissão para registrar" in sem_escopo
