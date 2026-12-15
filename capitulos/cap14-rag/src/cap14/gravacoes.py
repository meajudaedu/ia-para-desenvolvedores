"""Respostas gravadas para rodar o laboratório sem chave de API.

Valem só para o hash exato do prompt (capítulo 7) e são escolhidas
pela pergunta. O texto delas foi escrito à mão (veja DECISOES.md).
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
    casos = dados["casos"]

    def responder(mensagens: list[Mensagem]) -> str:
        # Escolhe pela pergunta e, quando a gravação pede, por um
        # trecho que precisa estar no contexto (fontes mudam).
        pergunta = mensagens[-1].conteudo
        contexto = mensagens[0].conteudo
        for c in casos:
            if (c["pergunta"] == pergunta
                    and c.get("se_contexto_tem", "") in contexto):
                return c["resposta"]
        raise KeyError(f"sem gravação para: {pergunta}")
    return ProvedorSimulado(responder)
