"""Respostas candidatas gravadas, no lugar de um modelo.

Os arquivos em dados/respostas/ foram escritos à mão. Cada
resposta cita seções pelo nome ([[Seção]]); aqui o nome vira o
número que a seção recebeu no contexto desta chamada.
"""
import re
from pathlib import Path

import yaml
from aurora_ia import Mensagem, ProvedorSimulado
from cap07.biblioteca import Prompt

from .dourado import DADOS, carregar

SECAO = re.compile(r'<fonte n="(\d+)"[^>]*secao="([^"]+)"')
MARCA = re.compile(r"\[\[(.+?)\]\]")


def provedor_de_respostas(prompt: Prompt,
                          pasta: Path = DADOS / "respostas"
                          ) -> ProvedorSimulado:
    arquivo = pasta / f"v{prompt.versao}.yaml"
    dados = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    assert dados["prompt"] == prompt.nome
    por_pergunta = {p.pergunta: dados["respostas"][p.id]
                    for p in carregar()}

    def responder(mensagens: list[Mensagem]) -> str:
        texto = por_pergunta[mensagens[-1].conteudo]
        numeros = {s: n for n, s in
                   SECAO.findall(mensagens[0].conteudo)}
        citadas = MARCA.findall(texto)
        if any(s not in numeros for s in citadas):
            return "NAO_ENCONTREI"    # a fonte não veio
        return MARCA.sub(lambda m: f"[{numeros[m[1]]}]", texto)
    return ProvedorSimulado(responder)
