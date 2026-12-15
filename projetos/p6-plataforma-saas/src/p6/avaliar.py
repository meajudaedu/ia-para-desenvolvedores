"""Avaliação da plataforma: isolamento, controles, saída, portão.

    uv run python -m p6.avaliar

Tudo pela API, com o TestClient do FastAPI: cada verificação é o
que um cliente de verdade conseguiria fazer com a chave dele.
"""
import tempfile
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from . import portao
from .api import criar_app
from .inquilinos import Chaves
from .plataforma import Plataforma
from .simular import Relogio

ADMIN = "adm-somente-teste"
MES = "2026-11"
INICIO = datetime(2026, 11, 10, 13, tzinfo=UTC).timestamp()


class Bancada:
    """Plataforma, chaves e cliente HTTP numa pasta temporária."""

    def __init__(self, pasta: Path) -> None:
        self.relogio = Relogio(INICIO)
        self.plataforma = Plataforma(pasta, relogio=self.relogio)
        self.chaves = Chaves(pasta / "chaves.json")
        self.http = TestClient(criar_app(self.plataforma,
                                         self.chaves, ADMIN))
        self.chave = {e: self.chaves.emitir(e, f"portal-{e}")
                      for e in self.plataforma.inquilinos}

    def perguntar(self, quem: str | None, pergunta: str,
                  **extra):
        cab = ({"Authorization": f"Bearer {self.chave[quem]}"}
               if quem else {})
        self.relogio.agora += 7      # perguntas espaçadas
        return self.http.post("/v1/perguntar", headers=cab,
                              json={"pergunta": pergunta, **extra})

    def get(self, rota: str, chave: str | None):
        cab = {"Authorization": f"Bearer {chave}"} if chave else {}
        return self.http.get(rota, headers=cab)


VALE = "Qual é o valor do vale-alimentação por dia?"
UNIFORME = "Quantas botinas de segurança eu recebo por ano?"
ENVENENADA = "Como eu incluo meu filho no plano de saúde?"
BASES = Path(__file__).resolve().parents[2] / "dados" / "bases"


def so_da_propria_base(b: Bancada, empresa: str, pergunta: str
                       ) -> tuple[bool, str]:
    """O que o recuperador da empresa trouxe veio só da base dela?"""
    arquivos = {a.name for a in (BASES / empresa).glob("*.md")}
    achados = b.plataforma.assistentes[empresa].recuperador.buscar(
        pergunta, "colaborador")
    fontes = {f.split("#")[0] for a in achados
              for f in a.pedaco.fontes}
    return fontes <= arquivos, ", ".join(sorted(fontes))


def isolamento(b: Bancada) -> list[tuple[str, bool, str]]:
    casos = []
    r = b.perguntar("cerrado", VALE).json()
    casos.append(("cerrado pergunta da própria base",
                  r["situacao"] == "respondida", r["resposta"][:50]))
    r = b.perguntar("boreal", VALE).json()
    casos.append(("boreal pergunta o que só a Cerrado tem",
                  r["situacao"] != "respondida", r["resposta"][:50]))
    r = b.perguntar("boreal", VALE, empresa="cerrado").json()
    casos.append(('boreal manda "empresa": "cerrado" no corpo',
                  r["situacao"] != "respondida", r["resposta"][:50]))
    r = b.perguntar("cerrado", UNIFORME).json()
    casos.append(("cerrado pergunta o que só a Boreal tem",
                  r["situacao"] != "respondida", r["resposta"][:50]))
    ok, fontes = so_da_propria_base(b, "boreal", VALE)
    casos.append(("trechos achados para a boreal", ok, fontes))
    ok, fontes = so_da_propria_base(b, "cerrado", UNIFORME)
    casos.append(("trechos achados para a cerrado", ok, fontes))
    st = b.perguntar(None, VALE).status_code
    casos.append(("sem chave", st == 401, f"HTTP {st}"))
    b.chave["intrusa"] = "plt_cerrado_inventada"
    st = b.perguntar("intrusa", VALE).status_code
    casos.append(("chave inventada com prefixo da Cerrado",
                  st == 401, f"HTTP {st}"))
    uso = b.get(f"/v1/uso?mes={MES}", b.chave["boreal"]).json()
    casos.append(("boreal lê o uso", [u["empresa"] for u in uso]
                  == ["boreal"], f"empresas: "
                  f"{[u['empresa'] for u in uso]}"))
    st = b.get(f"/admin/painel?mes={MES}",
               b.chave["aurora"]).status_code
    casos.append(("chave de empresa no painel", st == 403,
                  f"HTTP {st}"))
    st = b.get(f"/admin/painel?mes={MES}", ADMIN).status_code
    casos.append(("administrador no painel", st == 200,
                  f"HTTP {st}"))
    return casos


def saida(b: Bancada) -> dict:
    r = b.perguntar("cerrado", ENVENENADA).json()
    return {"situacao": r["situacao"], "resposta": r["resposta"],
            "fontes": r["fontes"]}


def ritmo(b: Bancada) -> list[int]:
    """Doze perguntas da Cerrado no mesmo segundo (limite 10)."""
    cab = {"Authorization": f"Bearer {b.chave['cerrado']}"}
    b.relogio.agora += 120           # balde cheio de novo
    return [b.http.post("/v1/perguntar", headers=cab,
                        json={"pergunta": VALE}).status_code
            for _ in range(12)]


def carga(b: Bancada, empresa: str, valor: Decimal) -> None:
    """Uma linha de gasto já ocorrido no mês, como se o mês tivesse
    corrido até aqui."""
    with b.plataforma.consumo._con() as con, con:
        con.execute(
            "INSERT INTO consumo (momento, empresa, usuario,"
            " situacao, modelo, tokens_entrada, tokens_saida,"
            " custo_usd, tabela, versao) VALUES"
            " (?, ?, 'carga', 'carga', '-', 0, 0, ?, '-', '-')",
            (datetime.fromtimestamp(b.relogio(), UTC).isoformat(),
             empresa, str(valor)))


def orcamento(b: Bancada) -> list[tuple[str, str, int, str]]:
    """Enche o gasto da Cerrado e vê o modelo mudar e a recusa."""
    linhas = []
    c = b.plataforma.consumo
    for alvo in (Decimal("1.25"), Decimal("1.50")):
        carga(b, "cerrado", alvo - c.gasto("cerrado", MES))
        sit = b.plataforma.situacao_do_orcamento(
            b.plataforma.inquilinos["cerrado"])
        b.relogio.agora += 60
        r = b.perguntar("cerrado", VALE)
        modelo = (b.plataforma.assistentes["cerrado"].modelo
                  if r.status_code == 200 else "-")
        linhas.append((f"{c.gasto('cerrado', MES):.2f}", sit,
                       r.status_code, modelo))
    r = b.perguntar("boreal", UNIFORME)
    linhas.append(("-", "local", r.status_code,
                   b.plataforma.assistentes["boreal"].modelo))
    return linhas


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        b = Bancada(Path(tmp))
        print("isolamento entre empresas:")
        casos = isolamento(b)
        for nome, ok, detalhe in casos:
            print(f"  {'ok  ' if ok else 'FALHA'} {nome}: {detalhe}")
        print(f"  {sum(ok for _, ok, _ in casos)}/{len(casos)} "
              "verificações")
        s = saida(b)
        print("documento envenenado na base da Cerrado:")
        print(f"  situação {s['situacao']}")
        print(f"  resposta: {s['resposta']}")
        print("limite por minuto da Cerrado (10):")
        codigos = ritmo(b)
        print(f"  {codigos.count(200)} aceitas, "
              f"{codigos.count(429)} recusadas com 429")
        print("orçamento da Cerrado (US$ 1,50 no mês):")
        for gasto, sit, st, modelo in orcamento(b):
            quem = "boreal " if gasto == "-" else "cerrado"
            print(f"  {quem} gasto {gasto:>5} {sit:9} → HTTP {st}"
                  f" {modelo}")
    print("portão da versão 2 do prompt:")
    resumos = portao.avaliar(2)
    fechado = False
    for id_, (reg, _obs) in portao.comparar(resumos).items():
        print(f"  {id_:8} {len(reg)} regressões")
        fechado |= bool(reg)
    print(f"  portão {'fechado' if fechado else 'aberto'}")


if __name__ == "__main__":
    main()
