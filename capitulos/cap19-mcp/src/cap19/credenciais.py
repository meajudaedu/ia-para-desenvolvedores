"""Tokens de acesso ao servidor MCP e os escopos de cada um.

O laboratório faz o papel do servidor de autorização com um
arquivo: cada token emitido vira uma linha com o hash dele, o
usuário do ERP, o cliente MCP e os escopos. O token em si só
aparece uma vez, na emissão. Em produção, quem emite é um
servidor OAuth (o da empresa ou um IdP), e este módulo vira a
conferência do token que ele assinou.
"""
import hashlib
import json
import secrets
import time
from pathlib import Path

from mcp.server.auth.provider import AccessToken

from cap11.usuarios import USUARIOS

ESCOPOS = {
    "erp:ler": "consultar clientes, produtos, estoque e pedidos",
    "pedidos:solicitar": "registrar pedido para aprovação",
}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Credenciais:
    def __init__(self, arquivo: Path, recurso: str) -> None:
        self.arquivo = arquivo
        self.recurso = recurso   # a URL do servidor MCP

    def _ler(self) -> dict:
        if not self.arquivo.exists():
            return {}
        return json.loads(self.arquivo.read_text())

    def emitir(self, login: str, cliente: str,
               escopos: list[str], dias: int = 7) -> str:
        if login not in USUARIOS:
            raise ValueError(f"usuário desconhecido: {login}")
        if not escopos or set(escopos) - ESCOPOS.keys():
            raise ValueError(f"escopos válidos: {list(ESCOPOS)}")
        token = "aur_" + secrets.token_urlsafe(24)
        tabela = self._ler()
        tabela[_hash(token)] = {
            "login": login, "cliente": cliente,
            "escopos": sorted(escopos), "recurso": self.recurso,
            "expira_em": int(time.time()) + dias * 86400}
        self.arquivo.write_text(json.dumps(tabela, indent=2))
        return token

    async def verify_token(self, token: str
                           ) -> AccessToken | None:
        """Chamado a cada requisição HTTP, antes do MCP."""
        linha = self._ler().get(_hash(token))
        if linha is None or linha["expira_em"] < time.time():
            return None
        if linha["recurso"] != self.recurso:
            return None   # token emitido para outro servidor
        return AccessToken(
            token=token, client_id=linha["cliente"],
            scopes=linha["escopos"], subject=linha["login"],
            expires_at=linha["expira_em"],
            resource=linha["recurso"])
