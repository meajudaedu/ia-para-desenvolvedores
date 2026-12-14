"""Roda os casos de regressão de um prompt.

    uv run python -m cap07.regressao revisar-diff
    uv run python -m cap07.regressao revisar-diff --versao 1
    AURORA_PROVEDOR=openai uv run python -m cap07.regressao \\
        revisar-diff --modelo <modelo> --gravar

Sem AURORA_PROVEDOR, as respostas vêm da gravação da versão,
que só vale para o hash exato do arquivo do prompt.
"""
import argparse
import datetime
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from aurora_ia import ProvedorLLM, ProvedorSimulado
from aurora_ia import criar_provedor

from .biblioteca import PASTA, ErroDePrompt, Prompt, carregar
from .biblioteca import renderizar
from .verificacoes import verificar


@dataclass
class Resultado:
    caso: str
    falhas: list[str]
    tokens: int

    @property
    def passou(self) -> bool:
        return not self.falhas


def casos(nome: str, pasta: Path = PASTA) -> list[dict]:
    arquivo = pasta / nome / "casos.yaml"
    return yaml.safe_load(arquivo.read_text(encoding="utf-8"))


def executar(prompt: Prompt, lista: list[dict],
             provedor: ProvedorLLM, modelo: str
             ) -> tuple[list[Resultado], dict[str, str]]:
    resultados, respostas = [], {}
    for caso in lista:
        mensagens = renderizar(prompt, **caso["variaveis"])
        r = provedor.gerar(mensagens, modelo=modelo,
                           max_tokens=prompt.max_tokens)
        respostas[caso["id"]] = r.texto
        falhas = [f for regra in caso["verificacoes"]
                  if (f := verificar(r.texto, regra))]
        tokens = r.tokens_entrada + r.tokens_saida
        resultados.append(Resultado(caso["id"], falhas, tokens))
    return resultados, respostas


def gravacao(prompt: Prompt,
             pasta: Path = PASTA) -> ProvedorSimulado:
    pasta_g = pasta / prompt.nome / "gravacoes"
    arquivo = pasta_g / f"v{prompt.versao}.yaml"
    if not arquivo.exists():
        raise ErroDePrompt(f"sem gravação para v{prompt.versao}")
    g = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
    if g["prompt_sha256"] != prompt.sha256:
        raise ErroDePrompt("gravação de outro texto; grave "
                           "com --gravar")
    por_caso = g["respostas"]
    ids = iter(c["id"] for c in casos(prompt.nome, pasta))
    return ProvedorSimulado(lambda _msgs: por_caso[next(ids)])


def gravar(prompt: Prompt, respostas: dict[str, str],
           origem: str, pasta: Path = PASTA) -> Path:
    destino = pasta / prompt.nome / "gravacoes"
    destino.mkdir(exist_ok=True)
    arquivo = destino / f"v{prompt.versao}.yaml"
    conteudo = {"prompt_sha256": prompt.sha256, "origem": origem,
                "respostas": respostas}
    arquivo.write_text(yaml.safe_dump(
        conteudo, allow_unicode=True, sort_keys=False, width=60),
        encoding="utf-8")
    return arquivo


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("nome")
    ap.add_argument("--versao", type=int)
    ap.add_argument("--modelo", default="simulado-1")
    ap.add_argument("--gravar", action="store_true")
    a = ap.parse_args()
    prompt = carregar(a.nome, a.versao)
    lista = casos(a.nome)
    nome_provedor = os.environ.get("AURORA_PROVEDOR", "gravacao")
    try:
        if nome_provedor == "gravacao":
            provedor = gravacao(prompt)
        else:
            provedor = criar_provedor(nome_provedor)
    except ErroDePrompt as erro:
        sys.exit(f"{prompt.nome} v{prompt.versao}: {erro}")
    resultados, respostas = executar(
        prompt, lista, provedor, a.modelo)
    print(f"{prompt.nome} v{prompt.versao} · {nome_provedor}")
    for r in resultados:
        print(f"  {r.caso:<24} {'ok' if r.passou else 'FALHOU'}")
        for falha in r.falhas:
            print(f"      {falha}")
    passaram = sum(r.passou for r in resultados)
    print(f"{passaram}/{len(resultados)} casos passaram")
    if a.gravar and nome_provedor != "gravacao":
        hoje = datetime.date.today().isoformat()
        print("gravado em", gravar(prompt, respostas,
                                   f"{a.modelo} em {hoje}"))
    return 0 if passaram == len(resultados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
