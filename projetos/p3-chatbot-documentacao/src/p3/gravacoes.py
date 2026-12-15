"""Respostas gravadas para rodar o projeto sem chave de API.

Dois prompts, um provedor. As respostas ao manual são as do
capítulo 22 (dados/respostas/v1.yaml, escritas à mão), escolhidas
pela pergunta. As reescritas de pergunta estão em
dados/condensacoes.yaml, também escritas à mão, escolhidas pela
última pergunta do histórico e pela pergunta nova. Nenhuma das
duas é saída de modelo; veja DECISOES.md.
"""
import re
from pathlib import Path

import yaml
from aurora_ia import Mensagem, ProvedorSimulado
from cap07.biblioteca import Prompt, renderizar
from cap22.candidatos import provedor_de_respostas

DADOS = Path(__file__).resolve().parents[2] / "dados"
TAG = re.compile(r"<(historico|pergunta)>\n(.*?)\n</\1>", re.S)


def condensacoes(arquivo: Path = DADOS / "condensacoes.yaml"
                 ) -> dict[tuple[str, str], str]:
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    return {(c["anterior"], c["pergunta"]): c["reescrita"]
            for c in dados["casos"]}


def provedor(condensar: Prompt, responder: Prompt
             ) -> ProvedorSimulado:
    respostas = provedor_de_respostas(responder)
    casos = condensacoes()
    sistema = renderizar(condensar, historico="",
                         pergunta="")[0].conteudo

    def responder_fn(mensagens: list[Mensagem]) -> str:
        if mensagens[0].conteudo != sistema:
            return respostas.gerar(mensagens, modelo="g").texto
        partes = dict(TAG.findall(mensagens[-1].conteudo))
        anterior = partes["historico"].splitlines()[-1][2:]
        chave = (anterior, partes["pergunta"])
        if chave not in casos:
            raise KeyError(f"sem reescrita gravada: {chave}")
        return casos[chave]
    return ProvedorSimulado(responder_fn)
