"""Provedores falsos que falam o formato de rede de cada um.

Os SDKs oficiais rodam de verdade; só a rede é trocada por um
httpx.MockTransport. Cada "servidor" lê o pedido que o SDK
montou, pega o texto gravado do capítulo 10 (escrito à mão, não
é saída de modelo) e devolve a resposta no formato JSON que a
documentação do provedor descreve. Os tokens são estimativas.
"""
import json
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx
import httpx2
from aurora_ia import tokens_aproximados
from aurora_ia.adaptadores import (ProvedorAnthropic,
                                   ProvedorOllama,
                                   ProvedorOpenAI)

Texto = Callable[[str], str]   # e-mail -> resposta gravada


def _openai(texto: str, modelo: str, entrada: int) -> dict:
    return {
        "id": "resp_falso", "object": "response",
        "created_at": 0, "model": modelo,
        "status": "completed",
        "output": [{
            "type": "message", "id": "msg_falso",
            "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": texto,
                         "annotations": []}]}],
        "usage": {
            "input_tokens": entrada,
            "output_tokens": tokens_aproximados(texto),
            "total_tokens": entrada + tokens_aproximados(texto),
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0}}}


def _anthropic(texto: str, modelo: str, entrada: int) -> dict:
    return {
        "id": "msg_falso", "type": "message",
        "role": "assistant", "model": modelo,
        "content": [{"type": "text", "text": texto}],
        "stop_reason": "end_turn", "stop_sequence": None,
        "usage": {"input_tokens": entrada,
                  "output_tokens": tokens_aproximados(texto),
                  "cache_read_input_tokens": 0,
                  "cache_creation_input_tokens": 0}}


def _ollama(texto: str, modelo: str, entrada: int) -> dict:
    return {"model": modelo, "done": True,
            "done_reason": "stop",
            "message": {"role": "assistant", "content": texto},
            "prompt_eval_count": entrada,
            "eval_count": tokens_aproximados(texto)}


def _email(corpo: dict) -> str:
    """O e-mail: a primeira mensagem do usuário, em qualquer
    formato (as seguintes são pedidos de correção)."""
    msgs = corpo.get("input") or corpo.get("messages")
    return next(m["content"] for m in msgs
                if m.get("role") == "user")


@dataclass
class ServidorFalso:
    """Guarda o que chegou e responde no formato do provedor."""

    formato: str                   # openai, anthropic, ollama
    texto: Texto
    falhas: list[int] = field(default_factory=list)
    recebidos: list[dict] = field(default_factory=list)

    def responder(self, req) -> tuple[int, dict]:
        corpo = json.loads(req.content or b"{}")
        self.recebidos.append(corpo)
        if self.falhas:
            status = self.falhas.pop(0)
            return status, {"error": {
                "type": "overloaded_error",
                "message": f"falha simulada {status}"}}
        email = _email(corpo)
        entrada = tokens_aproximados(json.dumps(corpo))
        montar = {"openai": _openai, "anthropic": _anthropic,
                  "ollama": _ollama}[self.formato]
        return 200, montar(self.texto(email), corpo["model"],
                           entrada)


def _transporte(servidor: ServidorFalso, lib):
    def handler(req):
        status, corpo = servidor.responder(req)
        return lib.Response(status, json=corpo)
    return lib.Client(transport=lib.MockTransport(handler))


def provedor_falso(formato: str, texto: Texto,
                   falhas: list[int] | None = None):
    """Adaptador real + SDK real + rede falsa."""
    s = ServidorFalso(formato, texto, list(falhas or []))
    match formato:
        case "openai":
            import openai
            cli = openai.OpenAI(
                api_key="falsa", base_url="http://falso/v1",
                max_retries=0,
                http_client=_transporte(s, httpx))
            p = ProvedorOpenAI(cli)
        case "anthropic":
            import anthropic
            cli = anthropic.Anthropic(
                api_key="falsa", base_url="http://falso",
                max_retries=0,
                http_client=_transporte(s, httpx2))
            p = ProvedorAnthropic(cli)
        case "ollama":
            p = ProvedorOllama("http://falso:11434",
                               cliente=_transporte(s, httpx))
        case _:
            raise ValueError(f"formato desconhecido: {formato}")
    return p, s
