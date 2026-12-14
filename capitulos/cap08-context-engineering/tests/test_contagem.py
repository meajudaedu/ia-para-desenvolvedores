"""Contadores remotos com os SDKs reais; só a rede é falsa."""
import json

import httpx
import httpx2

from cap08.contagem import ContadorAnthropic, ContadorOpenAI


def cliente_http(corpo, enviados, lib=httpx):
    def handler(req):
        enviados.append((req.url.path, json.loads(req.content)))
        return lib.Response(200, json=corpo)
    return lib.Client(transport=lib.MockTransport(handler))


def test_contador_anthropic_usa_count_tokens_e_guarda():
    import anthropic
    enviados = []
    cli = anthropic.Anthropic(
        api_key="teste", base_url="http://teste", max_retries=0,
        http_client=cliente_http({"input_tokens": 42}, enviados,
                                 httpx2))
    contador = ContadorAnthropic(cli, "modelo-teste")
    assert contador.contar("Olá, Aurora") == 42
    assert contador.contar("Olá, Aurora") == 42
    assert len(enviados) == 1
    caminho, corpo = enviados[0]
    assert caminho == "/v1/messages/count_tokens"
    assert corpo["messages"] == [
        {"role": "user", "content": "Olá, Aurora"}]


def test_contador_openai_usa_input_tokens():
    import openai
    enviados = []
    corpo = {"object": "response.input_tokens", "input_tokens": 37}
    cli = openai.OpenAI(
        api_key="teste", base_url="http://teste/v1", max_retries=0,
        http_client=cliente_http(corpo, enviados))
    assert ContadorOpenAI(cli, "modelo-teste").contar("Olá") == 37
    caminho, enviado = enviados[0]
    assert caminho == "/v1/responses/input_tokens"
    assert enviado == {"model": "modelo-teste", "input": "Olá"}
