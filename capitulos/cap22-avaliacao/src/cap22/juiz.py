"""Modelo como juiz: avaliar a fundamentação, e avaliar o juiz.

O juiz só serve se concordar com pessoas. Por isso o resultado
dele é comparado com rótulos humanos antes de ser usado.
"""
import json
from pathlib import Path

import yaml
from aurora_ia import Mensagem, ProvedorSimulado, estrito
from cap07.biblioteca import PASTA, Prompt, renderizar
from cap14.assistente import montar_contexto

from .dourado import DADOS

ESQUEMA = estrito({
    "type": "object",
    "properties": {
        "veredito": {"enum": ["fundamentada",
                              "nao_fundamentada"]},
        "motivo": {"type": "string"}},
    "required": ["veredito", "motivo"]})


def julgar(provedor, prompt: Prompt, modelo: str, pergunta: str,
           resposta: str, recuperados) -> dict:
    msgs = renderizar(prompt, pergunta=pergunta,
                      fontes=montar_contexto(recuperados),
                      resposta=resposta)
    r = provedor.gerar(msgs, modelo=modelo, esquema=ESQUEMA,
                       max_tokens=prompt.max_tokens)
    return json.loads(r.texto)


def juiz_gravado(prompt: Prompt) -> ProvedorSimulado:
    """Vereditos escritos à mão; veja o cabeçalho do arquivo."""
    arquivo = (PASTA / prompt.nome / "gravacoes"
               / f"v{prompt.versao}.yaml")
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    assert dados["prompt_sha256"] == prompt.sha256
    casos = dados["casos"]

    def responder(mensagens: list[Mensagem]) -> str:
        pedido = mensagens[-1].conteudo
        for c in casos:
            if (f"<pergunta>{c['pergunta']}</pergunta>" in pedido
                    and c["se_resposta_tem"] in pedido):
                return json.dumps(c["saida"], ensure_ascii=False)
        raise KeyError("sem veredito gravado")
    return ProvedorSimulado(responder)


def rotulos(arquivo: Path = DADOS / "rotulos-humanos.yaml"
            ) -> dict[str, dict[str, bool]]:
    return yaml.safe_load(arquivo.read_text(encoding="utf-8"))


def kappa(a: list[bool], b: list[bool]) -> float:
    """Kappa de Cohen: concordância além da esperada por acaso."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0
