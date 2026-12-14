"""Respostas gravadas para rodar o laboratório sem chave de API.

As gravações valem só para o hash exato do prompt (como no
capítulo 7) e são escolhidas pelo assunto do e-mail.
"""
from pathlib import Path

import yaml
from aurora_ia import Mensagem, ProvedorSimulado
from cap07.biblioteca import PASTA, Prompt


def provedor_gravado(prompt: Prompt,
                     pasta: Path = PASTA) -> ProvedorSimulado:
    arquivo = (pasta / prompt.nome / "gravacoes"
               / f"v{prompt.versao}.yaml")
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    if dados["prompt_sha256"] != prompt.sha256:
        raise SystemExit("gravação de outra versão do prompt; "
                         "grave de novo com um modelo real")
    filas = {c["assunto"]: list(c["respostas"])
             for c in dados["casos"]}

    def responder(mensagens: list[Mensagem]) -> str:
        email = mensagens[1].conteudo
        for assunto, fila in filas.items():
            if f"Subject: {assunto}\n" in email and fila:
                return fila.pop(0)
        raise KeyError("sem gravação para este e-mail")
    return ProvedorSimulado(responder)
