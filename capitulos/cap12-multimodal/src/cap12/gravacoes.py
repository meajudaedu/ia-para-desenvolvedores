"""Leituras escritas à mão para rodar o laboratório sem chave.

Não são saídas de modelo: imitam o que um modelo multimodal
devolveria para cada arquivo, inclusive um erro de leitura na
foto torta. Valem só para o hash exato do prompt.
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
    casos = {c["arquivo"]: c["resposta"] for c in dados["casos"]}

    def responder(mensagens: list[Mensagem]) -> str:
        nome = mensagens[1].anexos[0].nome
        if nome not in casos:
            raise KeyError(f"sem gravação para {nome}")
        return casos[nome]
    return ProvedorSimulado(responder)
