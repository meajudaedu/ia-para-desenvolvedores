"""Os adaptadores rodam com os SDKs oficiais de verdade; só a rede é simulada (httpx.MockTransport)."""
import json

import httpx
import httpx2
import pytest

from aurora_ia import ErroPermanente, ErroTransitorio, Mensagem
from aurora_ia.adaptadores import ProvedorAnthropic, ProvedorOllama, ProvedorOpenAI

MSGS = [Mensagem("system", "Responda em uma palavra."), Mensagem("user", "Capital de Goiás?")]


def cliente_http(resposta, guardar: list, lib=httpx):
    """Cliente HTTP que não sai da máquina: grava o corpo enviado e devolve a resposta pronta.

    O SDK da OpenAI usa o pacote httpx; o da Anthropic (2.x) usa o httpx2. Os dois têm a mesma interface.
    """
    def handler(req):
        guardar.append(json.loads(req.content or b"{}"))
        return resposta(req)
    return lib.Client(transport=lib.MockTransport(handler))


def test_openai_normaliza_tokens_e_envia_esforco():
    import openai
    enviados: list = []
    corpo = {"id": "resp_1", "object": "response", "created_at": 0, "model": "modelo-teste", "status": "completed",
             "output": [{"type": "message", "id": "m1", "role": "assistant", "status": "completed",
                         "content": [{"type": "output_text", "text": "Goiânia", "annotations": []}]}],
             "usage": {"input_tokens": 120, "output_tokens": 3, "total_tokens": 123,
                       "input_tokens_details": {"cached_tokens": 100}, "output_tokens_details": {"reasoning_tokens": 0}}}
    cli = openai.OpenAI(api_key="teste", base_url="http://teste/v1", max_retries=0,
                        http_client=cliente_http(lambda r: httpx.Response(200, json=corpo), enviados))
    r = ProvedorOpenAI(cli).gerar(MSGS, modelo="modelo-teste", max_tokens=10, esforco="low")
    assert r.texto == "Goiânia"
    assert (r.tokens_entrada, r.tokens_cache, r.tokens_saida) == (20, 100, 3)
    assert enviados[0]["instructions"] == "Responda em uma palavra."
    assert enviados[0]["reasoning"] == {"effort": "low"}
    assert enviados[0]["max_output_tokens"] == 10


def test_openai_429_vira_erro_transitorio_com_retry_after():
    import openai
    cli = openai.OpenAI(api_key="teste", base_url="http://teste/v1", max_retries=0, http_client=cliente_http(
        lambda r: httpx.Response(429, headers={"retry-after": "7"}, json={"error": {"message": "limite"}}), []))
    with pytest.raises(ErroTransitorio) as erro:
        ProvedorOpenAI(cli).gerar(MSGS, modelo="modelo-teste")
    assert erro.value.status == 429 and erro.value.espera_sugerida == 7


def test_anthropic_normaliza_tokens_e_envia_esforco():
    import anthropic
    enviados: list = []
    corpo = {"id": "msg_1", "type": "message", "role": "assistant", "model": "modelo-teste",
             "content": [{"type": "text", "text": "Goiânia"}], "stop_reason": "end_turn", "stop_sequence": None,
             "usage": {"input_tokens": 20, "output_tokens": 3, "cache_read_input_tokens": 100}}
    cli = anthropic.Anthropic(api_key="teste", base_url="http://teste", max_retries=0,
                              http_client=cliente_http(lambda r: httpx2.Response(200, json=corpo), enviados, httpx2))
    r = ProvedorAnthropic(cli).gerar(MSGS, modelo="modelo-teste", esforco="low")
    assert r.texto == "Goiânia"
    assert (r.tokens_entrada, r.tokens_cache, r.tokens_saida) == (20, 100, 3)
    assert enviados[0]["system"] == "Responda em uma palavra."
    assert enviados[0]["output_config"] == {"effort": "low"}


def test_anthropic_recusa_temperatura_antes_de_chamar():
    import anthropic
    enviados: list = []
    cli = anthropic.Anthropic(api_key="teste", base_url="http://teste", max_retries=0,
                              http_client=cliente_http(lambda r: httpx2.Response(500), enviados, httpx2))
    with pytest.raises(ErroPermanente):
        ProvedorAnthropic(cli).gerar(MSGS, modelo="modelo-teste", temperatura=0.2)
    assert enviados == []


def test_anthropic_400_vira_erro_permanente():
    import anthropic
    cli = anthropic.Anthropic(api_key="teste", base_url="http://teste", max_retries=0, http_client=cliente_http(
        lambda r: httpx2.Response(400, json={"type": "error", "error": {"type": "invalid_request_error", "message": "x"}}), [], httpx2))
    with pytest.raises(ErroPermanente):
        ProvedorAnthropic(cli).gerar(MSGS, modelo="modelo-teste")


def test_ollama_envia_temperatura_e_le_contagem_de_tokens():
    enviados: list = []
    corpo = {"model": "modelo-local", "message": {"role": "assistant", "content": "Goiânia"},
             "prompt_eval_count": 31, "eval_count": 4, "done": True}
    p = ProvedorOllama("http://teste:11434", cliente=cliente_http(lambda r: httpx.Response(200, json=corpo), enviados))
    r = p.gerar(MSGS, modelo="modelo-local", max_tokens=8, temperatura=0.0)
    assert (r.texto, r.tokens_entrada, r.tokens_saida) == ("Goiânia", 31, 4)
    assert enviados[0]["options"] == {"num_predict": 8, "temperature": 0.0}
    assert enviados[0]["stream"] is False
