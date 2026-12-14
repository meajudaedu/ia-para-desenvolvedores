"""Adaptadores dos provedores reais: OpenAI, Anthropic e Ollama.

Cada adaptador converte as Mensagens da Aurora para o formato do provedor,
chama a API e devolve uma Resposta normalizada. Os SDKs são importados só
quando o adaptador é criado, então quem usa apenas o provedor simulado não
precisa instalá-los.

Instalação dos extras:  uv sync --extra provedores
"""
import os
from collections.abc import Sequence
from typing import Any

from .modelos import Mensagem, Resposta
from .provedores import ErroDoProvedor, ErroPermanente, ErroTransitorio, erro_para_status
from .simulado import ProvedorSimulado


def _espera(headers: Any) -> float | None:
    """Lê o cabeçalho Retry-After (em segundos), quando o provedor manda."""
    try:
        valor = headers.get("retry-after") if headers is not None else None
        return float(valor) if valor is not None else None
    except (TypeError, ValueError):
        return None


def _separar_sistema(mensagens: Sequence[Mensagem]) -> tuple[str | None, list[dict[str, str]]]:
    sistema = "\n\n".join(m.conteudo for m in mensagens if m.papel == "system") or None
    conversa = [{"role": m.papel, "content": m.conteudo} for m in mensagens if m.papel != "system"]
    return sistema, conversa


class ProvedorOpenAI:
    """Responses API da OpenAI (SDK oficial `openai`)."""

    nome = "openai"

    def __init__(self, cliente: Any = None, *, timeout: float = 30.0) -> None:
        import openai
        self._openai = openai
        self._cliente = cliente or openai.OpenAI(timeout=timeout, max_retries=0)

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
              temperatura: float | None = None, esforco: str | None = None) -> Resposta:
        sistema, conversa = _separar_sistema(mensagens)
        parametros: dict[str, Any] = {"model": modelo, "input": conversa, "max_output_tokens": max_tokens}
        if sistema:
            parametros["instructions"] = sistema
        if temperatura is not None:
            parametros["temperature"] = temperatura
        if esforco is not None:
            parametros["reasoning"] = {"effort": esforco}
        try:
            r = self._cliente.responses.create(**parametros)
        except self._openai.APIStatusError as e:
            raise erro_para_status(e.status_code, str(e), _espera(e.response.headers)) from e
        except (self._openai.APITimeoutError, self._openai.APIConnectionError) as e:
            raise ErroTransitorio(str(e)) from e
        u = r.usage
        detalhes = getattr(u, "input_tokens_details", None)
        cache = (getattr(detalhes, "cached_tokens", 0) or 0) if detalhes else 0
        # Na OpenAI, input_tokens já inclui os tokens lidos do cache.
        return Resposta(texto=r.output_text, modelo=r.model, tokens_entrada=u.input_tokens - cache,
                        tokens_saida=u.output_tokens, tokens_cache=cache)


class ProvedorAnthropic:
    """Messages API da Anthropic (SDK oficial `anthropic`)."""

    nome = "anthropic"

    def __init__(self, cliente: Any = None, *, timeout: float = 30.0) -> None:
        import anthropic
        self._anthropic = anthropic
        self._cliente = cliente or anthropic.Anthropic(timeout=timeout, max_retries=0)

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
              temperatura: float | None = None, esforco: str | None = None) -> Resposta:
        if temperatura is not None:
            # Os modelos e o SDK atuais da Anthropic não aceitam mais temperatura (capítulo 3).
            raise ErroPermanente("a Anthropic não aceita temperatura nos modelos atuais; use esforco")
        sistema, conversa = _separar_sistema(mensagens)
        parametros: dict[str, Any] = {"model": modelo, "max_tokens": max_tokens, "messages": conversa}
        if sistema:
            parametros["system"] = sistema
        if esforco is not None:
            parametros["output_config"] = {"effort": esforco}
        try:
            r = self._cliente.messages.create(**parametros)
        except self._anthropic.APIStatusError as e:
            raise erro_para_status(e.status_code, str(e), _espera(e.response.headers)) from e
        except (self._anthropic.APITimeoutError, self._anthropic.APIConnectionError) as e:
            raise ErroTransitorio(str(e)) from e
        texto = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        u = r.usage
        # Na Anthropic, input_tokens NÃO inclui os tokens lidos do cache.
        return Resposta(texto=texto, modelo=r.model, tokens_entrada=u.input_tokens,
                        tokens_saida=u.output_tokens, tokens_cache=u.cache_read_input_tokens or 0)


class ProvedorOllama:
    """API HTTP do Ollama (modelos locais), sem SDK: só httpx."""

    nome = "ollama"

    def __init__(self, host: str | None = None, *, timeout: float = 120.0, cliente: Any = None) -> None:
        import httpx
        self._httpx = httpx
        self._host = (host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")
        self._cliente = cliente or httpx.Client(timeout=timeout)

    def gerar(self, mensagens: Sequence[Mensagem], *, modelo: str, max_tokens: int = 1024,
              temperatura: float | None = None, esforco: str | None = None) -> Resposta:
        opcoes: dict[str, Any] = {"num_predict": max_tokens}
        if temperatura is not None:
            opcoes["temperature"] = temperatura
        corpo = {"model": modelo, "stream": False, "options": opcoes,
                 "messages": [{"role": m.papel, "content": m.conteudo} for m in mensagens]}
        try:
            r = self._cliente.post(f"{self._host}/api/chat", json=corpo)
        except (self._httpx.TimeoutException, self._httpx.ConnectError) as e:
            raise ErroTransitorio(f"Ollama indisponível: {e}") from e
        if r.status_code >= 400:
            raise erro_para_status(r.status_code, r.text, _espera(r.headers))
        dados = r.json()
        return Resposta(texto=dados["message"]["content"], modelo=dados.get("model", modelo),
                        tokens_entrada=dados.get("prompt_eval_count", 0), tokens_saida=dados.get("eval_count", 0))


def criar_provedor(nome: str | None = None):
    """Cria o provedor escolhido em AURORA_PROVEDOR (padrão: simulado)."""
    nome = (nome or os.environ.get("AURORA_PROVEDOR", "simulado")).lower()
    match nome:
        case "simulado":
            return ProvedorSimulado()
        case "openai":
            return ProvedorOpenAI()
        case "anthropic":
            return ProvedorAnthropic()
        case "ollama":
            return ProvedorOllama()
    raise ErroDoProvedor(f"provedor desconhecido: {nome}")
