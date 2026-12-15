"""Servidor MCP do ERP da Aurora.

Expõe as ferramentas do capítulo 11 por protocolo. O servidor
é um servidor de recursos OAuth: cada requisição traz um token,
o token diz quem é o usuário e quais escopos o cliente recebeu,
e cada ferramenta confere o escopo dela antes de rodar. As
regras de negócio continuam no cap11: o vendedor só vê a
própria carteira e pedido só existe depois que um gerente
aprova.
"""
import json
import os
from pathlib import Path

from aurora_ia import ChamadaDeFerramenta
from mcp.server.auth.middleware.auth_context import (
    get_access_token)
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import (
    ResourceError, ResourceNotFoundError, ToolError)
from mcp.types import ToolAnnotations
from pydantic import Field

from cap11.banco import abrir
from cap11.ciclo import executar
from cap11.ferramentas import SemPermissao, _dono
from cap11.usuarios import USUARIOS, Usuario

from .credenciais import Credenciais

URL = os.environ.get("AURORA_MCP_URL", "http://127.0.0.1:8019")
LER, SOLICITAR = "erp:ler", "pedidos:solicitar"
ESCOPO_DA_FERRAMENTA = {
    "buscar_clientes": LER, "consultar_produto": LER,
    "consultar_estoque": LER, "listar_pedidos": LER,
    "solicitar_pedido": SOLICITAR,
}
CONSULTA = ToolAnnotations(read_only_hint=True,
                           open_world_hint=False)
REGISTRO = ToolAnnotations(read_only_hint=False,
                           destructive_hint=False,
                           idempotent_hint=False,
                           open_world_hint=False)


def quem_chama(escopo: str) -> Usuario:
    token = get_access_token()
    if token is None:
        raise ToolError("requisição sem token")
    if escopo not in token.scopes:
        raise ToolError(f"o token não tem o escopo {escopo}")
    return USUARIOS[token.subject]


class FiltroDeFerramentas:
    """tools/list só mostra o que o token pode chamar."""

    async def __call__(self, ctx, call_next):
        resultado = await call_next(ctx)
        token = get_access_token()
        if ctx.method != "tools/list" or token is None:
            return resultado
        resultado["tools"] = [
            t for t in resultado["tools"]
            if ESCOPO_DA_FERRAMENTA[t["name"]] in token.scopes]
        return resultado


def criar_servidor(banco: str, tokens: str
                   ) -> tuple[MCPServer, Credenciais]:
    credenciais = Credenciais(Path(tokens), recurso=f"{URL}/mcp")
    servidor = MCPServer(
        "erp-aurora", version="0.1.0",
        instructions=(
            "ERP da Distribuidora Aurora. Consultas respeitam a "
            "carteira do usuário. solicitar_pedido não cria "
            "pedido: registra para aprovação de um gerente."),
        token_verifier=credenciais,
        auth=AuthSettings(
            issuer_url=URL, resource_server_url=f"{URL}/mcp",
            required_scopes=[LER],
            validate_token_resource=True),
        middleware=[FiltroDeFerramentas()])

    def rodar(nome: str, escopo: str, args: dict) -> str:
        quem = quem_chama(escopo)
        erp = abrir(banco)
        try:
            r = executar(erp, quem, ChamadaDeFerramenta(
                "mcp", nome,
                json.dumps(args, ensure_ascii=False)))
        finally:
            erp.close()
        if r.erro:
            raise ToolError(r.conteudo)
        return r.conteudo

    @servidor.tool(annotations=CONSULTA)
    def buscar_clientes(termo: str) -> str:
        """Clientes da carteira do usuário pelo nome."""
        return rodar("buscar_clientes", LER, {"termo": termo})

    @servidor.tool(annotations=CONSULTA)
    def consultar_produto(termo: str) -> str:
        """Produto por SKU ou descrição, com preço."""
        return rodar("consultar_produto", LER, {"termo": termo})

    @servidor.tool(annotations=CONSULTA)
    def consultar_estoque(sku: str) -> str:
        """Quantidade em estoque de um SKU por depósito."""
        return rodar("consultar_estoque", LER, {"sku": sku})

    @servidor.tool(annotations=CONSULTA)
    def listar_pedidos(cliente_id: int,
                       situacao: str | None = None) -> str:
        """Pedidos de um cliente, opcionalmente por situação
        (aberto, faturado, entregue ou cancelado)."""
        return rodar("listar_pedidos", LER, {
            "cliente_id": cliente_id, "situacao": situacao})

    @servidor.tool(annotations=REGISTRO)
    def solicitar_pedido(
            cliente_id: int,
            itens: list[dict] = Field(description=(
                'Lista de {"sku": ..., "quantidade": ...}'))
    ) -> str:
        """Registra um pedido para aprovação de um gerente. O
        pedido só existe depois de aprovado no ERP."""
        return rodar("criar_pedido", SOLICITAR, {
            "cliente_id": cliente_id, "itens": itens})

    @servidor.resource("aurora://pedidos/{numero}",
                       mime_type="application/json")
    def pedido(numero: int) -> str:
        """Um pedido com os itens, se o cliente for da carteira
        de quem pergunta."""
        quem = quem_chama(LER)
        erp = abrir(banco)
        try:
            cab = erp.execute(
                "SELECT id, cliente_id, emissao, situacao"
                " FROM pedidos WHERE id = ?",
                (numero,)).fetchone()
            if cab is None:
                raise ResourceNotFoundError(f"pedido {numero}")
            _dono(erp, quem, cab["cliente_id"])
            itens = erp.execute(
                "SELECT sku, quantidade, preco FROM itens_pedido"
                " WHERE pedido_id = ?", (numero,)).fetchall()
        except SemPermissao as e:
            raise ResourceError(str(e)) from None
        finally:
            erp.close()
        return json.dumps({**dict(cab),
                           "itens": [dict(i) for i in itens]})

    @servidor.prompt()
    def preparar_visita(cliente: str) -> str:
        """Roteiro para preparar a visita a um cliente."""
        return (
            f"Vou visitar o cliente {cliente}. Busque o "
            "cadastro, "
            "liste os pedidos abertos e confira o estoque dos "
            "itens que ele mais compra. Termine com três pontos "
            "para eu tratar na visita. Não registre pedido.")

    return servidor, credenciais
