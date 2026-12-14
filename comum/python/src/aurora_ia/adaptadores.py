"""Adaptadores dos provedores reais: OpenAI, Anthropic e Ollama.

Cada adaptador converte as Mensagens da Aurora para o formato do provedor,
chama a API e devolve uma Resposta normalizada. Os SDKs são importados só
quando o adaptador é criado, então quem usa apenas o provedor simulado não
precisa instalá-los.

Recursos por capítulo: gerar (3), transmitir em fluxo (9), esquema de
saída estruturada (10), ferramentas (11) e anexos de imagem e PDF (12).

Instalação dos extras:  uv sync --extra provedores
"""
import base64
import json
import os
from collections.abc import Iterator, Sequence
from typing import Any

from .modelos import ChamadaDeFerramenta, Ferramenta, Mensagem, Resposta
from .provedores import (ErroDoProvedor, ErroPermanente, ErroTransitorio, FluxoInterrompido,
                         erro_para_status)
from .simulado import ProvedorSimulado


def _espera(headers: Any) -> float | None:
    """Lê o cabeçalho Retry-After (em segundos), quando o provedor manda."""
    try:
        valor = headers.get("retry-after") if headers is not None else None
        return float(valor) if valor is not None else None
    except (TypeError, ValueError):
        return None


def _b64(dados: bytes) -> str:
    return base64.standard_b64encode(dados).decode("ascii")


def _sistema(mensagens: Sequence[Mensagem]) -> str | None:
    return "\n\n".join(m.conteudo for m in mensagens if m.papel == "system") or None


def _despejar(item: Any) -> Any:
    return item.model_dump(exclude_none=True) if hasattr(item, "model_dump") else item


# ---------------------------------------------------------------- OpenAI

def _entrada_openai(mensagens: Sequence[Mensagem]) -> list[dict[str, Any]]:
    itens: list[dict[str, Any]] = []
    for m in mensagens:
        if m.papel == "system":
            continue
        if m.papel == "assistant" and m.itens_do_provedor:
            # A OpenAI pede de volta todos os itens da resposta, inclusive
            # os de raciocínio, quando a conversa continua com ferramentas.
            itens.extend(m.itens_do_provedor)
            continue
        for r in m.resultados:
            saida = f"ERRO: {r.conteudo}" if r.erro else r.conteudo
            itens.append({"type": "function_call_output", "call_id": r.id, "output": saida})
        if m.anexos:
            partes: list[dict[str, Any]] = []
            for a in m.anexos:
                url = f"data:{a.tipo};base64,{_b64(a.dados)}"
                if a.tipo == "application/pdf":
                    partes.append({"type": "input_file", "filename": a.nome, "file_data": url})
                else:
                    partes.append({"type": "input_image", "image_url": url})
            partes.append({"type": "input_text", "text": m.conteudo})
            itens.append({"role": m.papel, "content": partes})
        elif m.conteudo:
            itens.append({"role": m.papel, "content": m.conteudo})
        for c in m.chamadas:
            itens.append({"type": "function_call", "call_id": c.id, "name": c.nome,
                          "arguments": c.argumentos})
    return itens


class ProvedorOpenAI:
    """Responses API da OpenAI (SDK oficial `openai`)."""

    nome = "openai"

    def __init__(self, cliente: Any = None, *, timeout: float = 30.0) -> None:
        import openai
        self._openai = openai
        self._cliente = cliente or openai.OpenAI(timeout=timeout, max_retries=0)

    def _parametros(self, mensagens, modelo, max_tokens, temperatura, esforco,
                    esquema, ferramentas) -> dict[str, Any]:
        p: dict[str, Any] = {"model": modelo, "input": _entrada_openai(mensagens),
                             "max_output_tokens": max_tokens}
        if sistema := _sistema(mensagens):
            p["instructions"] = sistema
        if temperatura is not None:
            p["temperature"] = temperatura
        if esforco is not None:
            p["reasoning"] = {"effort": esforco}
        if esquema is not None:
            p["text"] = {"format": {"type": "json_schema", "name": "resposta",
                                    "schema": esquema, "strict": True}}
        if ferramentas:
            p["tools"] = [{"type": "function", "name": f.nome, "description": f.descricao,
                           "parameters": f.parametros, "strict": True} for f in ferramentas]
        return p

    def _erro(self, e: Exception) -> ErroDoProvedor:
        if isinstance(e, self._openai.APIStatusError):
            return erro_para_status(e.status_code, str(e), _espera(e.response.headers))
        return ErroTransitorio(str(e))

    def _normalizar(self, r: Any) -> Resposta:
        chamadas = tuple(ChamadaDeFerramenta(i.call_id, i.name, i.arguments)
                         for i in r.output if i.type == "function_call")
        recusou = any(getattr(c, "type", "") == "refusal"
                      for i in r.output if i.type == "message" for c in i.content)
        motivo = ("limite" if r.status == "incomplete" else "recusa" if recusou
                  else "ferramenta" if chamadas else "fim")
        u = r.usage
        detalhes = getattr(u, "input_tokens_details", None)
        cache = (getattr(detalhes, "cached_tokens", 0) or 0) if detalhes else 0
        # Na OpenAI, input_tokens já inclui os tokens lidos do cache.
        return Resposta(texto=r.output_text, modelo=r.model, tokens_entrada=u.input_tokens - cache,
                        tokens_saida=u.output_tokens, tokens_cache=cache, chamadas=chamadas,
                        motivo_parada=motivo,
                        itens_do_provedor=tuple(_despejar(i) for i in r.output))

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
              temperatura: float | None = None, esforco: str | None = None,
              esquema: dict | None = None, ferramentas: Sequence[Ferramenta] = ()) -> Resposta:
        p = self._parametros(mensagens, modelo, max_tokens, temperatura, esforco, esquema, ferramentas)
        try:
            r = self._cliente.responses.create(**p)
        except (self._openai.APIStatusError, self._openai.APITimeoutError,
                self._openai.APIConnectionError) as e:
            raise self._erro(e) from e
        return self._normalizar(r)

    def transmitir(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
                   esforco: str | None = None) -> Iterator[str | Resposta]:
        p = self._parametros(mensagens, modelo, max_tokens, None, esforco, None, ())
        entregou = False
        try:
            for evento in self._cliente.responses.create(**p, stream=True):
                match evento.type:
                    case "response.output_text.delta":
                        entregou = True
                        yield evento.delta
                    case "response.completed" | "response.incomplete":
                        yield self._normalizar(evento.response)
                        return
                    case "response.failed":
                        raise FluxoInterrompido(f"resposta falhou: {evento.response.error}")
                    case "error":
                        raise FluxoInterrompido(f"erro no fluxo: {evento.message}")
        except (self._openai.APIStatusError, self._openai.APITimeoutError,
                self._openai.APIConnectionError) as e:
            if entregou:
                raise FluxoInterrompido(str(e)) from e
            raise self._erro(e) from e
        # O iterador pode terminar sem erro e sem o evento final.
        raise FluxoInterrompido("o fluxo terminou sem o evento final")


# ------------------------------------------------------------- Anthropic

PARADAS_ANTHROPIC = {"end_turn": "fim", "stop_sequence": "fim", "pause_turn": "fim",
                     "max_tokens": "limite", "model_context_window_exceeded": "limite",
                     "tool_use": "ferramenta", "refusal": "recusa"}


def _conversa_anthropic(mensagens: Sequence[Mensagem]) -> list[dict[str, Any]]:
    conversa: list[dict[str, Any]] = []
    for m in mensagens:
        if m.papel == "system":
            continue
        if m.papel == "assistant" and m.itens_do_provedor:
            # Blocos originais, inclusive os de pensamento com assinatura.
            conversa.append({"role": "assistant", "content": list(m.itens_do_provedor)})
            continue
        blocos: list[dict[str, Any]] = []
        for r in m.resultados:
            blocos.append({"type": "tool_result", "tool_use_id": r.id,
                           "content": r.conteudo, "is_error": r.erro})
        for a in m.anexos:   # a Anthropic recomenda a imagem antes do texto
            tipo = "document" if a.tipo == "application/pdf" else "image"
            blocos.append({"type": tipo, "source": {"type": "base64", "media_type": a.tipo,
                                                    "data": _b64(a.dados)}})
        if m.conteudo:
            blocos.append({"type": "text", "text": m.conteudo})
        for c in m.chamadas:
            blocos.append({"type": "tool_use", "id": c.id, "name": c.nome,
                           "input": json.loads(c.argumentos or "{}")})
        simples = len(blocos) == 1 and blocos[0]["type"] == "text"
        conversa.append({"role": m.papel, "content": m.conteudo if simples else blocos})
    return conversa


class ProvedorAnthropic:
    """Messages API da Anthropic (SDK oficial `anthropic`)."""

    nome = "anthropic"

    def __init__(self, cliente: Any = None, *, timeout: float = 30.0) -> None:
        import anthropic
        self._anthropic = anthropic
        self._cliente = cliente or anthropic.Anthropic(timeout=timeout, max_retries=0)

    def _parametros(self, mensagens, modelo, max_tokens, temperatura, esforco,
                    esquema, ferramentas) -> dict[str, Any]:
        if temperatura is not None:
            # Os modelos e o SDK atuais da Anthropic não aceitam mais temperatura (capítulo 3).
            raise ErroPermanente("a Anthropic não aceita temperatura nos modelos atuais; use esforco")
        p: dict[str, Any] = {"model": modelo, "max_tokens": max_tokens,
                             "messages": _conversa_anthropic(mensagens)}
        if sistema := _sistema(mensagens):
            p["system"] = sistema
        config: dict[str, Any] = {}
        if esforco is not None:
            config["effort"] = esforco
        if esquema is not None:
            config["format"] = {"type": "json_schema", "schema": esquema}
        if config:
            p["output_config"] = config
        if ferramentas:
            p["tools"] = [{"name": f.nome, "description": f.descricao,
                           "input_schema": f.parametros, "strict": True} for f in ferramentas]
        return p

    def _erro(self, e: Exception) -> ErroDoProvedor:
        if isinstance(e, self._anthropic.APIStatusError):
            return erro_para_status(e.status_code, str(e), _espera(e.response.headers))
        return ErroTransitorio(str(e))

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
              temperatura: float | None = None, esforco: str | None = None,
              esquema: dict | None = None, ferramentas: Sequence[Ferramenta] = ()) -> Resposta:
        p = self._parametros(mensagens, modelo, max_tokens, temperatura, esforco, esquema, ferramentas)
        try:
            r = self._cliente.messages.create(**p)
        except (self._anthropic.APIStatusError, self._anthropic.APITimeoutError,
                self._anthropic.APIConnectionError) as e:
            raise self._erro(e) from e
        texto = "".join(b.text for b in r.content if b.type == "text")
        chamadas = tuple(ChamadaDeFerramenta(b.id, b.name, json.dumps(b.input, ensure_ascii=False))
                         for b in r.content if b.type == "tool_use")
        u = r.usage
        # Na Anthropic, input_tokens NÃO inclui os tokens lidos do cache.
        return Resposta(texto=texto, modelo=r.model, tokens_entrada=u.input_tokens,
                        tokens_saida=u.output_tokens, tokens_cache=u.cache_read_input_tokens or 0,
                        chamadas=chamadas, motivo_parada=PARADAS_ANTHROPIC.get(r.stop_reason, "fim"),
                        itens_do_provedor=tuple(_despejar(b) for b in r.content))

    def transmitir(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
                   esforco: str | None = None) -> Iterator[str | Resposta]:
        p = self._parametros(mensagens, modelo, max_tokens, None, esforco, None, ())
        partes: list[str] = []
        entrada = cache = saida = 0
        nome_modelo, motivo = modelo, "fim"
        try:
            for evento in self._cliente.messages.create(**p, stream=True):
                match evento.type:
                    case "message_start":
                        u = evento.message.usage
                        nome_modelo = evento.message.model
                        entrada, cache = u.input_tokens, u.cache_read_input_tokens or 0
                    case "content_block_delta" if evento.delta.type == "text_delta":
                        partes.append(evento.delta.text)
                        yield evento.delta.text
                    case "message_delta":
                        saida = evento.usage.output_tokens
                        motivo = PARADAS_ANTHROPIC.get(evento.delta.stop_reason, "fim")
                    case "message_stop":
                        yield Resposta(texto="".join(partes), modelo=nome_modelo,
                                       tokens_entrada=entrada, tokens_saida=saida,
                                       tokens_cache=cache, motivo_parada=motivo)
                        return
        except (self._anthropic.APIStatusError, self._anthropic.APITimeoutError,
                self._anthropic.APIConnectionError) as e:
            # Erro depois do status 200 chega como evento SSE; o SDK não repete.
            if partes:
                raise FluxoInterrompido(str(e)) from e
            raise self._erro(e) from e
        raise FluxoInterrompido("o fluxo terminou sem message_stop")


# ---------------------------------------------------------------- Ollama

class ProvedorOllama:
    """API HTTP do Ollama (modelos locais), sem SDK: só httpx."""

    nome = "ollama"

    def __init__(self, host: str | None = None, *, timeout: float = 120.0, cliente: Any = None) -> None:
        import httpx
        self._httpx = httpx
        self._host = (host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")
        self._cliente = cliente or httpx.Client(timeout=timeout)

    def _corpo(self, mensagens, modelo, max_tokens, temperatura, esquema, fluxo) -> dict[str, Any]:
        opcoes: dict[str, Any] = {"num_predict": max_tokens}
        if temperatura is not None:
            opcoes["temperature"] = temperatura
        msgs = []
        for m in mensagens:
            if m.chamadas or m.resultados:
                raise ErroPermanente("o adaptador do Ollama deste livro não implementa ferramentas")
            item: dict[str, Any] = {"role": m.papel, "content": m.conteudo}
            if m.anexos:
                if any(a.tipo == "application/pdf" for a in m.anexos):
                    raise ErroPermanente("o Ollama não recebe PDF; converta as páginas em imagens")
                item["images"] = [_b64(a.dados) for a in m.anexos]
            msgs.append(item)
        corpo: dict[str, Any] = {"model": modelo, "stream": fluxo, "options": opcoes, "messages": msgs}
        if esquema is not None:
            corpo["format"] = esquema
        return corpo

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
              temperatura: float | None = None, esforco: str | None = None,
              esquema: dict | None = None, ferramentas: Sequence[Ferramenta] = ()) -> Resposta:
        if ferramentas:
            raise ErroPermanente("o adaptador do Ollama deste livro não implementa ferramentas")
        corpo = self._corpo(mensagens, modelo, max_tokens, temperatura, esquema, False)
        try:
            r = self._cliente.post(f"{self._host}/api/chat", json=corpo)
        except (self._httpx.TimeoutException, self._httpx.ConnectError) as e:
            raise ErroTransitorio(f"Ollama indisponível: {e}") from e
        if r.status_code >= 400:
            raise erro_para_status(r.status_code, r.text, _espera(r.headers))
        dados = r.json()
        motivo = "limite" if dados.get("done_reason") == "length" else "fim"
        return Resposta(texto=dados["message"]["content"], modelo=dados.get("model", modelo),
                        tokens_entrada=dados.get("prompt_eval_count", 0),
                        tokens_saida=dados.get("eval_count", 0), motivo_parada=motivo)

    def transmitir(self, mensagens: Sequence[Mensagem], *, modelo: str,
                   max_tokens: int = 1024) -> Iterator[str | Resposta]:
        corpo = self._corpo(mensagens, modelo, max_tokens, None, None, True)
        partes: list[str] = []
        try:
            with self._cliente.stream("POST", f"{self._host}/api/chat", json=corpo) as r:
                if r.status_code >= 400:
                    raise erro_para_status(r.status_code, r.read().decode(), _espera(r.headers))
                for linha in r.iter_lines():   # uma linha JSON por pedaço
                    if not linha.strip():
                        continue
                    dados = json.loads(linha)
                    if texto := dados.get("message", {}).get("content", ""):
                        partes.append(texto)
                        yield texto
                    if dados.get("done"):
                        yield Resposta(texto="".join(partes), modelo=dados.get("model", modelo),
                                       tokens_entrada=dados.get("prompt_eval_count", 0),
                                       tokens_saida=dados.get("eval_count", 0),
                                       motivo_parada="limite" if dados.get("done_reason") == "length" else "fim")
                        return
        except (self._httpx.TimeoutException, self._httpx.TransportError) as e:
            if partes:
                raise FluxoInterrompido(str(e)) from e
            raise ErroTransitorio(f"Ollama indisponível: {e}") from e
        raise FluxoInterrompido("o fluxo terminou sem done")


def criar_provedor(nome: str | None = None):
    """Cria o provedor escolhido em AURORA_PROVEDOR (padrão: simulado)."""
    nome = (nome or os.environ.get("AURORA_PROVEDOR", "simulado")).lower()
    timeout = float(os.environ.get("AURORA_TIMEOUT_SEGUNDOS", "30"))
    match nome:
        case "simulado":
            # AURORA_SIMULADO_TEXTO: resposta fixa para demonstrações sem chave.
            texto = os.environ.get("AURORA_SIMULADO_TEXTO")
            return ProvedorSimulado((lambda _: texto) if texto else ())
        case "openai":
            return ProvedorOpenAI(timeout=timeout)
        case "anthropic":
            return ProvedorAnthropic(timeout=timeout)
        case "ollama":
            return ProvedorOllama()
    raise ErroDoProvedor(f"provedor desconhecido: {nome}")
