"""O agente de suporte do capítulo 17 com PydanticAI 2.81.

O framework dá o ciclo, a validação dos argumentos, os limites
de uso e as saídas finais tipadas. O freio de repetição, a
compactação, as notas e o rastro entram como ganchos.
"""
import json
from pathlib import Path

from cap17 import ferramentas as f
from cap17.agente import INSTRUCOES, OMITIDO
from pydantic_ai import (Agent, ModelRetry, RunContext,
                         ToolOutput, UsageLimits)
from pydantic_ai.capabilities import Hooks, ProcessHistory
from pydantic_ai.messages import ModelRequest, ToolReturnPart


class Repeticao(Exception):
    """A mesma chamada passou do limite; o atendimento para."""


MANTER = 2


def compactar(mensagens):
    com_resultado = [i for i, m in enumerate(mensagens)
                     if isinstance(m, ModelRequest) and any(
                         isinstance(p, ToolReturnPart)
                         for p in m.parts)]
    for i in com_resultado[:-MANTER]:
        for p in mensagens[i].parts:
            if isinstance(p, ToolReturnPart):
                p.content = OMITIDO
    return mensagens


def criar_agente(rastro: Path | None = None,
                 max_repeticoes: int = 2) -> Agent:
    vistas: dict[tuple[str, str], int] = {}
    if rastro:
        rastro.parent.mkdir(parents=True, exist_ok=True)
        rastro.write_text("", encoding="utf-8")

    def frear(ctx, *, call, tool_def, args):
        chave = (call.tool_name,
                 json.dumps(call.args_as_dict(), sort_keys=True))
        vistas[chave] = vistas.get(chave, 0) + 1
        if vistas[chave] > max_repeticoes:
            raise Repeticao(f"chamada repetida: {call.tool_name}")
        return args

    def registrar(ctx, *, call, tool_def, args, result):
        if rastro:
            linha = {"passo": ctx.run_step,
                     "ferramenta": call.tool_name,
                     "argumentos": call.args_as_dict(),
                     "resultado": str(result)[:300],
                     "tokens": ctx.usage.total_tokens}
            with rastro.open("a", encoding="utf-8") as arq:
                arq.write(json.dumps(linha, ensure_ascii=False)
                          + "\n")
        return result

    agente = Agent(
        instructions=INSTRUCOES,
        deps_type=f.Bancada,
        output_type=[
            ToolOutput(f.Responder, name="responder",
                       description="Proposta de resposta, com"
                       " as fontes consultadas."),
            ToolOutput(f.Escalar, name="escalar",
                       description="Passa o caso ao plantão.")],
        retries=2,
        capabilities=[
            Hooks(before_tool_execute=frear,
                  after_tool_execute=registrar),
            ProcessHistory(compactar)],
    )

    @agente.instructions
    def notas(ctx: RunContext[f.Bancada]) -> str:
        return "\n".join(f"- {n}" for n in ctx.deps.notas)

    @agente.tool
    def buscar_documentacao(ctx: RunContext[f.Bancada],
                            consulta: str) -> str:
        """Busca na documentação técnica da Aurora. Devolve
        até 3 trechos com a fonte (arquivo#seção)."""
        return f.buscar_documentacao(
            ctx.deps, f.BuscarDocumentacao(consulta=consulta))

    @agente.tool
    def consultar_servico(ctx: RunContext[f.Bancada],
                          servico: f.Servico) -> str:
        """Situação atual de um serviço."""
        return f.consultar_servico(
            ctx.deps, f.ConsultarServico(servico=servico))

    @agente.tool
    def buscar_logs(ctx: RunContext[f.Bancada],
                    servico: f.Servico, codigo: str | None,
                    limite: int) -> str:
        """Últimos eventos de log de um serviço."""
        return f.buscar_logs(ctx.deps, f.BuscarLogs(
            servico=servico, codigo=codigo, limite=limite))

    @agente.tool
    def anotar(ctx: RunContext[f.Bancada], nota: str) -> str:
        """Guarda uma nota curta para os próximos passos."""
        try:
            return f.anotar(ctx.deps, f.Anotar(nota=nota))
        except f.ErroDaFerramenta as e:
            raise ModelRetry(str(e))

    @agente.output_validator
    def conferir_fontes(ctx: RunContext[f.Bancada], saida):
        if isinstance(saida, f.Responder):
            novas = set(saida.fontes) - ctx.deps.fontes_vistas
            if novas:
                raise ModelRetry("fonte não consultada: "
                                 + ", ".join(sorted(novas)))
        return saida

    return agente


LIMITES = UsageLimits(request_limit=8, total_tokens_limit=20_000)
