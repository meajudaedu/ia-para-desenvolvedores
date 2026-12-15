"""Roda o conjunto dourado no assistente e mede cada resposta."""
import os
import statistics
from dataclasses import dataclass, field

from cap07.biblioteca import Prompt
from cap14.assistente import Assistente

from . import metricas
from .dourado import Item
from .rastreio import ms


@dataclass
class Linha:
    item: Item
    situacao: str
    texto: str
    posicao: int | None
    problemas: list[str]
    fatos: int
    ms_total: float
    ms_recuperar: float
    ms_gerar: float | None
    tokens: tuple[int, int] | None    # entrada, saída
    recuperados: list = field(default_factory=list, repr=False)

    @property
    def respondeu(self) -> bool:
        return self.situacao == "respondida"

    @property
    def decisao_certa(self) -> bool:
        return self.respondeu == self.item.deve_responder

    @property
    def completa(self) -> bool:
        return (self.respondeu
                and self.fatos == len(self.item.fatos))


def rodar(itens: list[Item], assistente: Assistente, tracer,
          memoria) -> list[Linha]:
    linhas = []
    for it in itens:
        memoria.clear()
        with tracer.start_as_current_span("rag.perguntar") as s:
            s.set_attribute("avaliacao.item", it.id)
            r = assistente.perguntar(it.pergunta, it.perfil)
            s.set_attribute("rag.situacao", r.situacao)
        spans = {x.name.split()[0]: x
                 for x in memoria.get_finished_spans()}
        chat = spans.get("chat")
        linhas.append(Linha(
            it, r.situacao, r.texto,
            metricas.posicao(r.recuperados, it.esperados),
            (metricas.fundamentacao(r.texto, r.recuperados)
             if r.situacao == "respondida" else []),
            (metricas.fatos_presentes(r.texto, it.fatos)
             if r.situacao == "respondida" else 0),
            ms(spans["rag.perguntar"]),
            ms(spans["rag.recuperar"]),
            ms(chat) if chat else None,
            (chat.attributes["gen_ai.usage.input_tokens"],
             chat.attributes["gen_ai.usage.output_tokens"])
            if chat else None,
            r.recuperados))
    return linhas


def p95(valores: list[float]) -> float:
    return statistics.quantiles(valores, n=20)[-1]


def resumo(linhas: list[Linha], prompt: Prompt,
           limiar: float, reranker: bool) -> dict:
    resp = [x for x in linhas if x.item.deve_responder]
    nao = [x for x in linhas if not x.item.deve_responder]
    pos = [x.posicao for x in resp]
    ditas = [x for x in linhas if x.respondeu]
    chamadas = [x.tokens for x in linhas if x.tokens]
    total = [x.ms_total for x in linhas]
    return {
        "config": {
            "prompt": f"{prompt.nome} v{prompt.versao}",
            "embeddings": os.environ.get("AURORA_EMBEDDINGS",
                                         "simulado"),
            "reranker": reranker, "limiar": limiar},
        "recuperacao": {
            "acerto@1": sum(p == 1 for p in pos),
            "acerto@4": sum(p is not None for p in pos),
            "mrr": round(sum(1 / p for p in pos if p)
                         / len(pos), 3)},
        "decisao": {
            "respondiveis_respondidas":
                sum(x.respondeu for x in resp),
            "recusas_certas": sum(not x.respondeu for x in nao),
            "erradas": [x.item.id for x in linhas
                        if not x.decisao_certa]},
        "qualidade": {
            "completas": sum(x.completa for x in resp),
            "sem_fundamento": [x.item.id for x in ditas
                               if x.problemas]},
        "latencia_ms": {
            "p50": round(statistics.median(total), 1),
            "p95": round(p95(total), 1),
            "recuperar_p50": round(statistics.median(
                [x.ms_recuperar for x in linhas]), 1)},
        "tokens": {
            "chamadas": len(chamadas),
            "entrada_media": round(statistics.mean(
                [e for e, _ in chamadas]), 1) if chamadas else 0,
            "saida_media": round(statistics.mean(
                [s for _, s in chamadas]), 1) if chamadas else 0},
        "totais": {"respondiveis": len(resp), "outras": len(nao)},
    }
