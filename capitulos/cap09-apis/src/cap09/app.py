"""API intermediária entre o front-end e o provedor de IA.

O navegador nunca vê a chave do provedor. Ele fala com esta
API usando uma chave da Aurora; a API identifica a empresa,
confere o orçamento do dia, chama o modelo com tempo limite e
repetição, e grava o consumo de cada chamada.
"""
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field

from aurora_ia import (ErroPermanente, ErroTransitorio,
                       FluxoInterrompido, Mensagem,
                       RegistroDeConsumo, Resposta, com_retry,
                       tokens_aproximados)

from .chaves import Chaves, Cliente
from .config import Config


class Pergunta(BaseModel):
    texto: str = Field(min_length=1, max_length=4000)


def criar_app(provedor, chaves: Chaves,
              registro: RegistroDeConsumo,
              config: Config = Config()) -> FastAPI:
    app = FastAPI(title="API de IA da Aurora")
    if config.origens:
        app.add_middleware(
            CORSMiddleware, allow_origins=list(config.origens),
            allow_methods=["POST", "GET"],
            allow_headers=["Authorization", "Content-Type"])

    def cliente(authorization: Annotated[
            str, Header()] = "") -> Cliente:
        tipo, _, chave = authorization.partition(" ")
        quem = chaves.identificar(chave)
        if tipo != "Bearer" or quem is None:
            raise HTTPException(401, "chave inválida")
        return quem

    def dentro_do_orcamento(
            quem: Annotated[Cliente, Depends(cliente)]
    ) -> Cliente:
        hoje = datetime.now(UTC).replace(
            hour=0, minute=0, second=0, microsecond=0)
        gasto = registro.total_da_empresa(quem.empresa, hoje)
        if gasto >= config.orcamento_diario:
            raise HTTPException(
                429, "orçamento diário da empresa esgotado")
        return quem

    def mensagens(p: Pergunta) -> list[Mensagem]:
        return [Mensagem("system", config.instrucoes),
                Mensagem("user", p.texto)]

    def chamar(funcao):
        """Repete erros transitórios e traduz os de vez."""
        try:
            return com_retry(funcao, tentativas=config.tentativas)
        except ErroTransitorio as e:
            raise HTTPException(
                503, "provedor indisponível; tente mais tarde"
            ) from e
        except ErroPermanente as e:
            # O detalhe vai para o log, não para o navegador.
            raise HTTPException(
                502, "falha ao consultar o modelo") from e

    def gravar(quem: Cliente, r: Resposta) -> str:
        valor = registro.registrar(
            quem.empresa, quem.usuario, r, config.preco)
        return f"{valor:.6f}"

    @app.post("/v1/respostas")
    def responder(p: Pergunta, quem: Annotated[
            Cliente, Depends(dentro_do_orcamento)]) -> dict:
        r = chamar(lambda: provedor.gerar(
            mensagens(p), modelo=config.modelo,
            max_tokens=config.max_tokens))
        return {"texto": r.texto, "modelo": r.modelo,
                "completa": r.motivo_parada == "fim",
                "tokens_entrada": r.tokens_entrada,
                "tokens_saida": r.tokens_saida,
                "custo_usd": gravar(quem, r)}

    def abrir_fluxo(p: Pergunta) -> tuple[str, Iterator]:
        """Repete só até o primeiro pedaço chegar.

        Roda como dependência, antes de a resposta começar:
        se falhar aqui, o cliente recebe um status de erro.
        """
        def tentar():
            fluxo = provedor.transmitir(
                mensagens(p), modelo=config.modelo,
                max_tokens=config.max_tokens)
            try:
                return next(fluxo), fluxo
            except FluxoInterrompido as e:
                # Nada saiu ainda: dá para tentar de novo.
                raise ErroTransitorio(str(e)) from e
        return chamar(tentar)

    @app.post("/v1/respostas/fluxo",
              response_class=EventSourceResponse)
    def transmitir(
        quem: Annotated[Cliente, Depends(dentro_do_orcamento)],
        aberto: Annotated[tuple, Depends(abrir_fluxo)],
    ) -> Iterator[ServerSentEvent]:
        primeiro, fluxo = aberto
        entregue: list[str] = []
        item = primeiro
        try:
            while not isinstance(item, Resposta):
                entregue.append(item)
                yield ServerSentEvent(event="trecho", data=item)
                item = next(fluxo)
        except FluxoInterrompido:
            # Já saiu texto: não dá para repetir às escondidas.
            texto = "".join(entregue)
            item = Resposta(texto, config.modelo, 0,
                            tokens_aproximados(texto),
                            motivo_parada="limite")
            gravar(quem, item)  # estimativa: sem contagem final
            yield ServerSentEvent(event="erro", data={
                "mensagem": "resposta interrompida"})
            return
        yield ServerSentEvent(event="fim", data={
            "completa": item.motivo_parada == "fim",
            "tokens_saida": item.tokens_saida,
            "custo_usd": gravar(quem, item)})

    @app.get("/v1/consumo")
    def consumo(quem: Annotated[Cliente, Depends(cliente)]
                ) -> dict:
        hoje = datetime.now(UTC).replace(
            hour=0, minute=0, second=0, microsecond=0)
        gasto = registro.total_da_empresa(quem.empresa, hoje)
        return {"empresa": quem.empresa,
                "gasto_hoje_usd": f"{gasto:.6f}",
                "orcamento_usd": f"{config.orcamento_diario}"}

    return app
