"""Rastros com OpenTelemetry: um span por etapa de cada pergunta.

Os nomes de atributos gen_ai.* seguem as convenções semânticas
de GenAI do OpenTelemetry, que em dezembro de 2026 ainda estão em
desenvolvimento (veja o capítulo 22).
"""
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter \
    import InMemorySpanExporter


def configurar(otlp: str | None = None
               ) -> tuple[trace.Tracer, InMemorySpanExporter]:
    provedor = TracerProvider(resource=Resource.create(
        {"service.name": "assistente-do-manual"}))
    memoria = InMemorySpanExporter()
    provedor.add_span_processor(SimpleSpanProcessor(memoria))
    if otlp:   # por exemplo, http://127.0.0.1:4318/v1/traces
        from opentelemetry.exporter.otlp.proto.http \
            .trace_exporter import OTLPSpanExporter
        provedor.add_span_processor(
            SimpleSpanProcessor(OTLPSpanExporter(endpoint=otlp)))
    return provedor.get_tracer("cap22"), memoria


class RecuperadorRastreado:
    """Envolve o recuperador do capítulo 14 num span."""

    def __init__(self, recuperador, tracer: trace.Tracer) -> None:
        self.interno, self.tracer = recuperador, tracer

    def buscar(self, pergunta: str, perfil: str, k: int = 4):
        with self.tracer.start_as_current_span(
                "rag.recuperar") as span:
            achados = self.interno.buscar(pergunta, perfil, k)
            span.set_attribute("rag.k", k)
            span.set_attribute("rag.melhor_nota", max(
                (a.nota for a in achados), default=0.0))
            span.set_attribute("rag.fontes", [
                f for a in achados for f in a.pedaco.fontes])
            return achados


class ProvedorRastreado:
    """Envolve o provedor num span "chat" com atributos gen_ai."""

    def __init__(self, provedor, tracer: trace.Tracer,
                 nome_provedor: str) -> None:
        self.interno, self.tracer = provedor, tracer
        self.nome = nome_provedor

    def gerar(self, mensagens, *, modelo: str, **opcoes):
        with self.tracer.start_as_current_span(
                f"chat {modelo}",
                kind=trace.SpanKind.CLIENT) as span:
            span.set_attribute("gen_ai.operation.name", "chat")
            span.set_attribute("gen_ai.provider.name", self.nome)
            span.set_attribute("gen_ai.request.model", modelo)
            r = self.interno.gerar(mensagens, modelo=modelo,
                                   **opcoes)
            span.set_attribute("gen_ai.response.model", r.modelo)
            span.set_attribute("gen_ai.usage.input_tokens",
                               r.tokens_entrada)
            span.set_attribute("gen_ai.usage.output_tokens",
                               r.tokens_saida)
            span.set_attribute("gen_ai.response.finish_reasons",
                               [r.motivo_parada])
            return r


def ms(span: ReadableSpan) -> float:
    return (span.end_time - span.start_time) / 1e6


def arvore(spans: list[ReadableSpan]) -> list[str]:
    """Texto com os spans de um rastro, filhos recuados."""
    filhos: dict[int | None, list[ReadableSpan]] = {}
    for s in spans:
        pai = s.parent.span_id if s.parent else None
        filhos.setdefault(pai, []).append(s)
    linhas: list[str] = []

    def andar(pai, nivel):
        for s in sorted(filhos.get(pai, []),
                        key=lambda x: x.start_time):
            linhas.append(f"{'  ' * nivel}{s.name}  "
                          f"{ms(s):.1f} ms")
            for k, v in s.attributes.items():
                if k.startswith(("gen_ai.usage", "rag.melhor",
                                 "rag.situacao")):
                    linhas.append(f"{'  ' * nivel}  {k}={v}")
            andar(s.context.span_id, nivel + 1)
    andar(None, 0)
    return linhas
