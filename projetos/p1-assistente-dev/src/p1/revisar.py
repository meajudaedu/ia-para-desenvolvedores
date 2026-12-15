"""Revisa a branch atual de um repositório.

    uv run python -m p1.revisar --cenario 2-taxa-anapolis
    uv run python -m p1.revisar --repo ../meu-projeto \\
        --descricao-arquivo descricao-do-pr.md

Sem AURORA_PROVEDOR (ou com "simulado"), as respostas do modelo
vêm de dados/gravacoes.yaml, escritas à mão. Com um provedor real,
informe AURORA_MODELO; --gravar guarda as respostas novas.

Código de saída 1 quando a branch fica bloqueada (para o CI).
"""
import argparse
import os
import sys
from pathlib import Path

from aurora_ia import criar_provedor
from cap24.precos import carregar as carregar_precos

from . import cenarios, relatorio
from .assistente import revisar_branch
from .gravado import Gravador, ProvedorGravado
from .revisor import Cache

GRAVACOES = cenarios.DADOS / "gravacoes.yaml"


def provedor_e_modelo(gravar: bool):
    nome = os.environ.get("AURORA_PROVEDOR", "simulado")
    if nome == "simulado":
        return ProvedorGravado(GRAVACOES), "gravado"
    provedor = criar_provedor(nome)
    if gravar:
        provedor = Gravador(provedor, GRAVACOES,
                            f"gravado com {nome} em "
                            f"{os.environ['AURORA_MODELO']}")
    return provedor, os.environ["AURORA_MODELO"]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", type=Path)
    p.add_argument("--cenario", choices=cenarios.nomes())
    p.add_argument("--trabalho", type=Path, default=Path("trabalho"))
    p.add_argument("--descricao-arquivo", type=Path)
    p.add_argument("--preco", default="claude-sonnet-5-5")
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--gravar", action="store_true")
    a = p.parse_args()
    descricao = None
    if a.cenario:
        repo = cenarios.preparar(a.trabalho, a.cenario)
        descricao = cenarios.descricao(a.cenario)
    elif a.repo:
        repo = a.repo.resolve()
    else:
        p.error("informe --repo ou --cenario")
    if a.descricao_arquivo:
        descricao = a.descricao_arquivo.read_text(encoding="utf-8")
    provedor, modelo = provedor_e_modelo(a.gravar)
    pasta = repo / ".revisor"
    pasta.mkdir(exist_ok=True)
    r = revisar_branch(repo, provedor, modelo,
                       Cache(pasta / "cache.sqlite"),
                       carregar_precos(), a.preco, descricao)
    (pasta / "relatorio.md").write_text(relatorio.markdown(r),
                                        encoding="utf-8")
    (pasta / "relatorio.json").write_text(relatorio.como_json(r),
                                          encoding="utf-8")
    print(relatorio.markdown(r) if a.markdown
          else relatorio.terminal(r))
    if isinstance(provedor, Gravador):
        provedor.salvar()
    return 1 if r.situacao == "bloqueada" else 0


if __name__ == "__main__":
    sys.exit(main())
