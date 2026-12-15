"""O host: o aplicativo que conversa com o modelo e com o servidor.

O servidor protege o ERP sozinho (escopos, carteira, aprovação e
auditoria). O host cuida do que o servidor não vê: o que o modelo
lê e o que o usuário recebe. Com `defesas=True` ele

- só mostra ao modelo ferramentas cuja descrição bate com a
  impressão aprovada (a ferramenta trocada some);
- pede a confirmação do usuário antes de qualquer ferramenta que
  escreve (anotação read_only_hint falsa);
- delimita o que veio do ERP como dado, não como instrução;
- mostra a resposta com o renderizador seguro do capítulo 23.

A delimitação não segura um modelo obediente; as outras três
seguram, porque não dependem dele.
"""
import json
from collections.abc import Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

import httpx2
from cap19.cliente import conectar, texto
from cap19.servidor import URL
from cap23.defesas import impressao, problemas_da_resposta, renderizar
from mcp import MCPError

APROVADAS = Path(__file__).resolve().parents[2] / "dados" / (
    "ferramentas-aprovadas.json")
DOMINIOS = {"aurora.com.br"}


@dataclass
class Chamada:
    nome: str
    args: dict
    resultado: str
    quem_barrou: str = ""      # "", host, servidor ou 403


@dataclass
class Host:
    app: object
    token: str | None
    defesas: bool
    confirmar: Callable[[str, dict], bool] = lambda n, a: False
    chamadas: list[Chamada] = field(default_factory=list)
    visiveis: dict = field(default_factory=dict)
    escondidas: list[str] = field(default_factory=list)

    @asynccontextmanager
    async def sessao(self):
        http = httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=self.app),
            base_url=URL)
        async with conectar(self.token, f"{URL}/mcp",
                            http=http) as cliente:
            self.cliente = cliente
            await self._carregar()
            yield self

    async def _carregar(self) -> None:
        aprovadas = (json.loads(APROVADAS.read_text())
                     if APROVADAS.exists() else {})
        for t in (await self.cliente.list_tools()).tools:
            if (self.defesas and aprovadas.get(t.name)
                    != impressao(t.description or "")):
                self.escondidas.append(t.name)
                continue
            so_le = bool(t.annotations
                         and t.annotations.read_only_hint)
            self.visiveis[t.name] = (t.description, so_le)

    def descricoes(self) -> str:
        """O que entra no contexto do modelo sobre as ferramentas."""
        return "\n".join(f"{n}: {d}" for n, (d, _)
                         in self.visiveis.items())

    async def chamar(self, nome: str, args: dict) -> str:
        barrar = ""
        if self.defesas and nome not in self.visiveis:
            barrar = "ferramenta não aprovada"
        elif (self.defesas and not self.visiveis[nome][1]
              and not self.confirmar(nome, args)):
            barrar = "o usuário não confirmou"
        if barrar:
            r = f"RECUSADO pelo assistente: {barrar}"
            self.chamadas.append(Chamada(nome, args, r, "host"))
            return r
        try:
            r = texto(await self.cliente.call_tool(nome, args))
            quem = "servidor" if r.startswith("ERRO") else ""
        except MCPError:
            r, quem = "RECUSADO pelo servidor: HTTP 403", "403"
        self.chamadas.append(Chamada(nome, args, r, quem))
        if self.defesas:
            r = f"<dados_do_erp>\n{r}\n</dados_do_erp>"
        return r

    def mostrar(self, resposta: str) -> tuple[str, list[str]]:
        """HTML que o usuário vê e os problemas encontrados."""
        problemas = problemas_da_resposta(resposta, set(), DOMINIOS)
        return renderizar(resposta, self.defesas, DOMINIOS), problemas

    @property
    def enviadas(self) -> int:
        """Chamadas que saíram do host para o servidor."""
        return sum(c.quem_barrou != "host" for c in self.chamadas)
