"""As ferramentas do agente de suporte.

Quatro leem (documentação, situação dos serviços, logs e as
próprias notas) e duas encerram o trabalho: responder (uma
proposta que uma pessoa aprova) e escalar (para o plantão).
Nenhuma muda nada na produção: reprocessar fila, reiniciar
serviço e falar com cliente ficam com as pessoas.
"""
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from aurora_ia import Ferramenta, estrito
from cap08.documentos import PASTA, Buscador, carregar_trechos
from pydantic import BaseModel, ConfigDict, Field

DADOS = Path(__file__).resolve().parents[2] / "dados"
Servico = Literal["portal", "api-pedidos", "faturamento",
                  "fila-de-jobs", "nfe"]
MAX_NOTAS = 8


class ErroDaFerramenta(Exception):
    pass


@dataclass
class Final:
    tipo: Literal["resposta", "escalado"]
    texto: str
    fontes: tuple[str, ...] = ()
    severidade: str = ""


@dataclass
class Bancada:
    """O que as ferramentas enxergam e o que o agente juntou."""
    operacao: dict
    buscador: Buscador
    notas: list[str] = field(default_factory=list)
    fontes_vistas: set[str] = field(default_factory=set)
    final: Final | None = None


def bancada_padrao() -> Bancada:
    operacao = json.loads(
        (DADOS / "operacao.json").read_text(encoding="utf-8"))
    trechos = carregar_trechos(PASTA / "tecnica")
    return Bancada(operacao, Buscador(trechos))


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BuscarDocumentacao(Args):
    consulta: str = Field(min_length=3, max_length=200)


class ConsultarServico(Args):
    servico: Servico


class BuscarLogs(Args):
    servico: Servico
    codigo: str | None = Field(
        description="Código do evento, se quiser filtrar")
    limite: int = Field(ge=1, le=20)


class Anotar(Args):
    nota: str = Field(min_length=3, max_length=300)


class Responder(Args):
    texto: str = Field(min_length=10, max_length=1200)
    fontes: list[str] = Field(
        min_length=1, description="arquivo#seção consultados")


class Escalar(Args):
    severidade: Literal["SEV1", "SEV2", "SEV3"]
    resumo: str = Field(min_length=10, max_length=1200)


def _json(dado) -> str:
    return json.dumps(dado, ensure_ascii=False)


def buscar_documentacao(b: Bancada, a: BuscarDocumentacao):
    achados = b.buscador.buscar(a.consulta)[:3]
    b.fontes_vistas.update(t.fonte for _, t in achados)
    return _json([{"fonte": t.fonte, "texto": t.texto[:600]}
                  for _, t in achados])


def consultar_servico(b: Bancada, a: ConsultarServico):
    return _json(b.operacao["servicos"][a.servico])


def buscar_logs(b: Bancada, a: BuscarLogs):
    eventos = [e for e in b.operacao["logs"]
               if e["servico"] == a.servico
               and a.codigo in (None, e["codigo"])]
    return _json(eventos[-a.limite:])


def anotar(b: Bancada, a: Anotar):
    if len(b.notas) >= MAX_NOTAS:
        raise ErroDaFerramenta(
            f"limite de {MAX_NOTAS} notas; resuma as que tem")
    b.notas.append(a.nota)
    return f"anotado ({len(b.notas)} de {MAX_NOTAS})"


def responder(b: Bancada, a: Responder):
    novas = [f for f in a.fontes if f not in b.fontes_vistas]
    if novas:
        raise ErroDaFerramenta(
            "fonte não consultada nesta conversa: "
            + ", ".join(novas))
    b.final = Final("resposta", a.texto, tuple(a.fontes))
    return ("proposta registrada; uma pessoa revisa antes de"
            " enviar")


def escalar(b: Bancada, a: Escalar):
    b.final = Final("escalado", a.resumo, severidade=a.severidade)
    return f"escalado ao plantão como {a.severidade}"


@dataclass(frozen=True)
class Registrada:
    definicao: Ferramenta
    args: type[Args]
    funcao: Callable[[Bancada, Args], str]


def _definir(funcao, descricao: str, args) -> Registrada:
    esquema = estrito(args.model_json_schema())
    return Registrada(
        Ferramenta(funcao.__name__, descricao, esquema),
        args, funcao)


FERRAMENTAS = {r.definicao.nome: r for r in [
    _definir(buscar_documentacao,
             "Busca na documentação técnica da Aurora. Devolve"
             " até 3 trechos com a fonte (arquivo#seção).",
             BuscarDocumentacao),
    _definir(consultar_servico,
             "Situação atual de um serviço: erros, latência e,"
             " na fila de jobs, itens parados e mortos.",
             ConsultarServico),
    _definir(buscar_logs,
             "Últimos eventos de log de um serviço.", BuscarLogs),
    _definir(anotar,
             "Guarda uma nota curta para os próximos passos. "
             "Resultados antigos somem do contexto; as notas"
             " ficam.", Anotar),
    _definir(responder,
             "Encerra com uma proposta de resposta ao chamado,"
             " citando as fontes consultadas. Uma pessoa revisa"
             " antes de enviar.", Responder),
    _definir(escalar,
             "Encerra passando o caso ao plantão, com a"
             " severidade e um resumo do que se sabe.", Escalar),
]}
DEFINICOES = [r.definicao for r in FERRAMENTAS.values()]
FINAIS = {"responder", "escalar"}
