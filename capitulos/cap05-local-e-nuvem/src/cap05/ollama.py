"""Cliente mínimo da API HTTP do Ollama, com as métricas de desempenho de cada resposta."""

import os
from dataclasses import dataclass

import httpx

NS = (
    1_000_000_000  # o Ollama informa as durações em nanossegundos
)


@dataclass(frozen=True)
class Medicao:
    texto: str
    tokens_entrada: int
    tokens_saida: int
    segundos_total: float
    segundos_carga: float  # tempo para carregar o modelo na memória (alto na 1ª chamada)
    tokens_por_segundo: float  # velocidade de geração da resposta


class Ollama:
    def __init__(
        self,
        host: str | None = None,
        cliente: httpx.Client | None = None,
    ) -> None:
        self.host = (
            host
            or os.environ.get(
                "OLLAMA_HOST", "http://127.0.0.1:11434"
            )
        ).rstrip("/")
        self.http = cliente or httpx.Client(timeout=300)

    def modelos_instalados(self) -> list[str]:
        r = self.http.get(f"{self.host}/api/tags")
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]

    def modelos_carregados(self) -> list[dict]:
        """Modelos na memória agora, com o quanto está na GPU (size_vram) e o total (size)."""
        r = self.http.get(f"{self.host}/api/ps")
        r.raise_for_status()
        return [
            {
                "nome": m["name"],
                "memoria_gb": round(m["size"] / 1024**3, 1),
                "na_gpu": round(
                    m.get("size_vram", 0) / m["size"], 2
                )
                if m.get("size")
                else 0.0,
            }
            for m in r.json().get("models", [])
        ]

    def conversar(self, modelo: str, mensagens: list[dict], *,
                  temperatura: float = 0.2,
                  max_tokens: int = 400) -> Medicao:
        opcoes = {"temperature": temperatura, "num_predict": max_tokens}
        corpo = {"model": modelo, "messages": mensagens,
                 "stream": False, "options": opcoes}
        r = self.http.post(f"{self.host}/api/chat", json=corpo)
        r.raise_for_status()
        d = r.json()
        saida = d.get("eval_count", 0)
        geracao = d.get("eval_duration", 0) / NS   # segundos gerando
        velocidade = round(saida / geracao, 1) if geracao else 0.0
        return Medicao(
            texto=d["message"]["content"],
            tokens_entrada=d.get("prompt_eval_count", 0),
            tokens_saida=saida,
            segundos_total=d.get("total_duration", 0) / NS,
            segundos_carga=d.get("load_duration", 0) / NS,
            tokens_por_segundo=velocidade,
        )
