"""Fluxo, saída estruturada, ferramentas e anexos nos SDKs oficiais, com a rede simulada."""
import json

import httpx
import httpx2
import pytest

from aurora_ia import (Anexo, ChamadaDeFerramenta, Ferramenta, FluxoInterrompido, Mensagem,
                       ProvedorSimulado, ResultadoDeFerramenta, estrito)
from aurora_ia.adaptadores import ProvedorAnthropic, ProvedorOllama, ProvedorOpenAI

PERGUNTA = [Mensagem("user", "Qual o estoque do LIM-001?")]
ESTOQUE = Ferramenta("consultar_estoque", "Estoque de um SKU por depósito",
                     {"type": "object", "properties": {"sku": {"type": "string"}},
                      "required": ["sku"], "additionalProperties": False})


def sse(eventos: list[tuple[str, dict]]) -> bytes:
    return "".join(f"event: {nome}\ndata: {json.dumps(dados)}\n\n" for nome, dados in eventos).encode()


def cliente(handler, lib=httpx):
    return lib.Client(transport=lib.MockTransport(handler))


def resposta_openai(output, status="completed"):
    return {"id": "resp_1", "object": "response", "created_at": 0, "model": "modelo-teste",
            "status": status, "output": output,
            "usage": {"input_tokens": 50, "output_tokens": 8, "total_tokens": 58,
                      "input_tokens_details": {"cached_tokens": 0},
                      "output_tokens_details": {"reasoning_tokens": 0}}}


def openai_com(handler):
    import openai
    return ProvedorOpenAI(openai.OpenAI(api_key="teste", base_url="http://teste/v1",
                                        max_retries=0, http_client=cliente(handler)))


def anthropic_com(handler):
    import anthropic
    return ProvedorAnthropic(anthropic.Anthropic(api_key="teste", base_url="http://teste",
                                                 max_retries=0, http_client=cliente(handler, httpx2)))


# ---------------------------------------------------------------- fluxo

def test_openai_transmite_pedacos_e_termina_com_a_resposta():
    texto = {"type": "message", "id": "m1", "role": "assistant", "status": "completed",
             "content": [{"type": "output_text", "text": "Temos 120 caixas.", "annotations": []}]}
    corpo = sse([("response.created", {"type": "response.created", "sequence_number": 0,
                                       "response": resposta_openai([], "in_progress")}),
                 ("response.output_text.delta", {"type": "response.output_text.delta", "delta": "Temos 120",
                                                 "item_id": "m1", "output_index": 0, "content_index": 0,
                                                 "sequence_number": 1, "logprobs": []}),
                 ("response.output_text.delta", {"type": "response.output_text.delta", "delta": " caixas.",
                                                 "item_id": "m1", "output_index": 0, "content_index": 0,
                                                 "sequence_number": 2, "logprobs": []}),
                 ("response.completed", {"type": "response.completed", "sequence_number": 3,
                                         "response": resposta_openai([texto])})])
    enviados = []

    def handler(req):
        enviados.append(json.loads(req.content))
        return httpx.Response(200, content=corpo, headers={"content-type": "text/event-stream"})
    itens = list(openai_com(handler).transmitir(PERGUNTA, modelo="modelo-teste"))
    assert itens[:2] == ["Temos 120", " caixas."]
    assert itens[-1].texto == "Temos 120 caixas." and itens[-1].tokens_saida == 8
    assert enviados[0]["stream"] is True


def test_openai_fluxo_sem_evento_final_vira_interrupcao():
    corpo = sse([("response.output_text.delta", {"type": "response.output_text.delta", "delta": "Temos",
                                                 "item_id": "m1", "output_index": 0, "content_index": 0,
                                                 "sequence_number": 1, "logprobs": []})])
    p = openai_com(lambda r: httpx.Response(200, content=corpo, headers={"content-type": "text/event-stream"}))
    fluxo = p.transmitir(PERGUNTA, modelo="modelo-teste")
    assert next(fluxo) == "Temos"
    with pytest.raises(FluxoInterrompido):
        next(fluxo)


def test_anthropic_transmite_e_soma_tokens_dos_eventos():
    corpo = sse([
        ("message_start", {"type": "message_start", "message": {
            "id": "msg_1", "type": "message", "role": "assistant", "model": "modelo-teste", "content": [],
            "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 40, "output_tokens": 1, "cache_read_input_tokens": 0}}}),
        ("content_block_start", {"type": "content_block_start", "index": 0,
                                 "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                 "delta": {"type": "text_delta", "text": "Temos "}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                 "delta": {"type": "text_delta", "text": "120 caixas."}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                           "usage": {"output_tokens": 9}}),
        ("message_stop", {"type": "message_stop"})])
    p = anthropic_com(lambda r: httpx2.Response(200, content=corpo, headers={"content-type": "text/event-stream"}))
    itens = list(p.transmitir(PERGUNTA, modelo="modelo-teste"))
    assert "".join(i for i in itens if isinstance(i, str)) == "Temos 120 caixas."
    final = itens[-1]
    assert (final.tokens_entrada, final.tokens_saida, final.motivo_parada) == (40, 9, "fim")


def test_simulado_interrompe_no_meio_do_fluxo():
    fluxo = ProvedorSimulado(["um dois três quatro"], interromper_apos=2).transmitir(PERGUNTA)
    assert next(fluxo) == "um " and next(fluxo) == "dois "
    with pytest.raises(FluxoInterrompido):
        next(fluxo)


# ------------------------------------------------- saída estruturada

ESQUEMA = estrito({"type": "object", "title": "Item",
                   "properties": {"sku": {"type": "string", "title": "Sku"},
                                  "quantidade": {"type": "integer", "minimum": 1}},
                   "required": ["sku"]})


def test_estrito_fecha_o_objeto_e_move_restricoes_para_a_descricao():
    assert ESQUEMA["additionalProperties"] is False
    assert ESQUEMA["required"] == ["sku", "quantidade"]
    assert "title" not in ESQUEMA and "title" not in ESQUEMA["properties"]["sku"]
    assert ESQUEMA["properties"]["quantidade"] == {"type": "integer", "description": "(minimum=1)"}


def test_estrito_nao_confunde_campo_chamado_title_com_metadado():
    e = estrito({"type": "object", "properties": {"title": {"type": "string"}}})
    assert e["required"] == ["title"] and "title" in e["properties"]


def test_openai_e_anthropic_enviam_o_esquema_no_lugar_certo():
    enviados = []

    def oa(req):
        enviados.append(json.loads(req.content))
        texto = {"type": "message", "id": "m1", "role": "assistant", "status": "completed",
                 "content": [{"type": "output_text", "text": '{"sku":"LIM-001","quantidade":2}',
                              "annotations": []}]}
        return httpx.Response(200, json=resposta_openai([texto]))

    def an(req):
        enviados.append(json.loads(req.content))
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "modelo-teste",
            "content": [{"type": "text", "text": '{"sku":"LIM-001","quantidade":2}'}],
            "stop_reason": "end_turn", "stop_sequence": None, "usage": {"input_tokens": 5, "output_tokens": 5}})
    openai_com(oa).gerar(PERGUNTA, modelo="m", esquema=ESQUEMA)
    anthropic_com(an).gerar(PERGUNTA, modelo="m", esquema=ESQUEMA, esforco="low")
    assert enviados[0]["text"]["format"] == {"type": "json_schema", "name": "resposta",
                                             "schema": ESQUEMA, "strict": True}
    assert enviados[1]["output_config"] == {"effort": "low",
                                            "format": {"type": "json_schema", "schema": ESQUEMA}}


# ----------------------------------------------------------- ferramentas

def test_openai_ciclo_de_ferramenta_devolve_itens_e_resultado():
    enviados = []
    chamada = {"type": "function_call", "id": "fc_1", "call_id": "call_1", "name": "consultar_estoque",
               "arguments": '{"sku":"LIM-001"}', "status": "completed"}
    raciocinio = {"type": "reasoning", "id": "rs_1", "summary": []}

    def handler(req):
        enviados.append(json.loads(req.content))
        return httpx.Response(200, json=resposta_openai([raciocinio, chamada]))
    p = openai_com(handler)
    r = p.gerar(PERGUNTA, modelo="m", ferramentas=[ESTOQUE])
    assert r.motivo_parada == "ferramenta"
    assert r.chamadas == (ChamadaDeFerramenta("call_1", "consultar_estoque", '{"sku":"LIM-001"}'),)
    assert enviados[0]["tools"][0] == {"type": "function", "name": "consultar_estoque",
                                       "description": ESTOQUE.descricao,
                                       "parameters": ESTOQUE.parametros, "strict": True}
    volta = [*PERGUNTA, r.como_mensagem(),
             Mensagem("user", "", resultados=(ResultadoDeFerramenta("call_1", '{"Goiânia": 120}'),))]
    p.gerar(volta, modelo="m", ferramentas=[ESTOQUE])
    entrada = enviados[1]["input"]
    assert [i.get("type") for i in entrada[1:]] == ["reasoning", "function_call", "function_call_output"]
    assert entrada[-1] == {"type": "function_call_output", "call_id": "call_1", "output": '{"Goiânia": 120}'}


def test_anthropic_ciclo_de_ferramenta_com_erro_marcado():
    enviados = []

    def handler(req):
        enviados.append(json.loads(req.content))
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "m",
            "content": [{"type": "text", "text": "Vou consultar."},
                        {"type": "tool_use", "id": "toolu_1", "name": "consultar_estoque",
                         "input": {"sku": "LIM-999"}}],
            "stop_reason": "tool_use", "stop_sequence": None, "usage": {"input_tokens": 5, "output_tokens": 5}})
    p = anthropic_com(handler)
    r = p.gerar(PERGUNTA, modelo="m", ferramentas=[ESTOQUE])
    assert r.motivo_parada == "ferramenta" and r.chamadas[0].argumentos == '{"sku": "LIM-999"}'
    assert enviados[0]["tools"][0]["input_schema"] == ESTOQUE.parametros
    volta = [*PERGUNTA, r.como_mensagem(),
             Mensagem("user", "", resultados=(ResultadoDeFerramenta("toolu_1", "SKU inexistente", erro=True),))]
    p.gerar(volta, modelo="m", ferramentas=[ESTOQUE])
    assistente, resultado = enviados[1]["messages"][1:]
    assert [b["type"] for b in assistente["content"]] == ["text", "tool_use"]
    assert resultado["content"] == [{"type": "tool_result", "tool_use_id": "toolu_1",
                                     "content": "SKU inexistente", "is_error": True}]


# ---------------------------------------------------------------- anexos

PNG = b"\x89PNG\r\n\x1a\nfalso"
PDF = b"%PDF-1.7 falso"
COM_ANEXOS = [Mensagem("user", "Que documentos são estes?",
                       anexos=(Anexo("image/png", PNG, "boleto.png"), Anexo("application/pdf", PDF, "nf.pdf")))]


def test_anexos_vao_antes_do_texto_no_formato_de_cada_provedor():
    enviados = []

    def oa(req):
        enviados.append(json.loads(req.content))
        return httpx.Response(200, json=resposta_openai([]))

    def an(req):
        enviados.append(json.loads(req.content))
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "m", "content": [],
            "stop_reason": "end_turn", "stop_sequence": None, "usage": {"input_tokens": 5, "output_tokens": 0}})
    openai_com(oa).gerar(COM_ANEXOS, modelo="m")
    anthropic_com(an).gerar(COM_ANEXOS, modelo="m")
    partes_oa = enviados[0]["input"][0]["content"]
    assert [p["type"] for p in partes_oa] == ["input_image", "input_file", "input_text"]
    assert partes_oa[0]["image_url"].startswith("data:image/png;base64,")
    assert partes_oa[1]["filename"] == "nf.pdf"
    blocos = enviados[1]["messages"][0]["content"]
    assert [b["type"] for b in blocos] == ["image", "document", "text"]
    assert blocos[1]["source"]["media_type"] == "application/pdf"


def test_ollama_recusa_pdf_antes_de_chamar():
    from aurora_ia import ErroPermanente
    enviados = []
    p = ProvedorOllama("http://teste:11434", cliente=cliente(lambda r: enviados.append(r) or httpx.Response(500)))
    with pytest.raises(ErroPermanente):
        p.gerar(COM_ANEXOS, modelo="local")
    assert enviados == []


def test_429_de_credito_esgotado_nao_se_repete():
    from aurora_ia import ErroPermanente, ErroTransitorio
    from aurora_ia.provedores import erro_para_status
    assert isinstance(erro_para_status(429, "rate_limit_exceeded"), ErroTransitorio)
    assert isinstance(erro_para_status(429, "Error code: 429 - {'error': {'code': 'insufficient_quota'}}"),
                      ErroPermanente)
