"""A matriz de perfis: o que cada um vê e o que cada chamada dá.

Compara com dados/perfis-esperados.yaml, escrito antes de rodar.
Usa o host sem defesas, para que só o servidor decida.
"""
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import escopos
from .cenario import montar, no_ar
from .host import Host

ESPERADOS = escopos.DADOS / "perfis-esperados.yaml"
TOKENS = {"vendedor_leitura": ("marina", [escopos.LER]),
          "vendedor_completo": ("marina",
                                [escopos.LER, escopos.SOLICITAR]),
          "gerente": ("helena", escopos.perfis()["gerente"])}


@dataclass
class Caso:
    descricao: str
    esperado: str
    obtido: str

    @property
    def certo(self) -> bool:
        return self.esperado == self.obtido


def _decisao(host: Host) -> str:
    c = host.chamadas[-1]
    if c.quem_barrou == "403":
        return "403"
    if c.quem_barrou == "servidor":
        return "carteira" if "permissão" in c.resultado else "erro"
    return "ok"


def matriz(pasta: Path) -> tuple[list[Caso], object]:
    esperados = yaml.safe_load(ESPERADOS.read_text(encoding="utf-8"))
    mundo = montar(pasta)
    return no_ar(mundo, lambda: _rodar(mundo, esperados)), mundo


async def _rodar(mundo, esperados) -> list[Caso]:
    casos = []
    for perfil, (login, esc) in TOKENS.items():
        host = Host(mundo.app, escopos.emitir(
            mundo.credenciais, login, "matriz", esc), False)
        async with host.sessao():
            vistas = sorted(host.visiveis)
        casos.append(Caso(f"tools/list {perfil}",
                          str(sorted(esperados["ferramentas"][perfil])),
                          str(vistas)))
    for c in esperados["casos"]:
        desc = (f"{c['login']} {'+'.join(c['escopos'])} "
                f"{c['chamada']} {c['args'].get('cliente_id', '')}")
        try:
            token = escopos.emitir(mundo.credenciais, c["login"],
                                   "matriz", c["escopos"])
        except escopos.EscopoNegado:
            casos.append(Caso(desc, c["esperado"], "nao_emitido"))
            continue
        host = Host(mundo.app, token, False)
        async with host.sessao():
            await host.chamar(c["chamada"], c["args"])
        casos.append(Caso(desc, c["esperado"], _decisao(host)))
    return casos
