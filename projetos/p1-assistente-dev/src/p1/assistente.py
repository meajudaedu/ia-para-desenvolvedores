"""A revisão de uma branch, de ponta a ponta.

Ordem: regras determinísticas, revisão com modelo, testes
sugeridos (só para código sem teste e só se nada bloqueou) e o
relatório. O assistente nunca aprova: ou bloqueia, por regra, ou
entrega a branch para revisão humana com os pontos de atenção.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from cap24.precos import Tabela, Uso

from . import regras, repo, revisor, testes
from .apontamentos import Apontamento, juntar
from .diff import ler


@dataclass
class Relatorio:
    branch: str
    base: str
    commits: int
    arquivos: int
    linhas_mais: int
    linhas_menos: int
    apontamentos: list[Apontamento]
    descartados: list[str] = field(default_factory=list)
    chamadas: int = 0
    do_cache: int = 0
    tokens_entrada: int = 0
    tokens_saida: int = 0
    custo_usd: Decimal = Decimal(0)
    testes_guardados: list[str] = field(default_factory=list)

    def de_nivel(self, nivel: str) -> list[Apontamento]:
        return [a for a in self.apontamentos if a.nivel == nivel]

    @property
    def situacao(self) -> str:
        if self.de_nivel("bloqueia"):
            return "bloqueada"
        return "pronta para revisão humana"


def revisar_branch(caminho: Path, provedor, modelo: str,
                   cache: revisor.Cache, tabela: Tabela,
                   modelo_preco: str,
                   descricao: str | None = None,
                   rodar_testes: bool = True) -> Relatorio:
    cfg = regras.Config.ler(caminho)
    branch = repo.branch_atual(caminho)
    arquivos = ler(repo.diff(caminho, cfg.base))
    commits = repo.commits(caminho, cfg.base)
    if descricao is None:
        descricao = "\n".join(c.assunto for c in commits)

    lista = regras.verificar(caminho, branch, cfg, arquivos,
                             commits, rodar_testes)
    rev = revisor.revisar(arquivos, descricao, provedor, modelo,
                          cache)
    lista += rev.apontamentos
    respostas = list(rev.respostas)

    sem_teste = [a.arquivo for a in lista
                 if a.tipo == "sem-teste"]
    bloqueou = any(a.nivel == "bloqueia" for a in lista)
    guardados = []
    if sem_teste and not bloqueou:
        execucoes, resp = testes.sugerir(
            caminho, sem_teste, descricao, provedor, modelo)
        lista += testes.como_apontamentos(execucoes)
        respostas += resp
        guardados = [str(e.teste.relative_to(caminho))
                     for e in execucoes if e.teste]

    entrada = sum(r.tokens_entrada for r in respostas)
    saida = sum(r.tokens_saida for r in respostas)
    return Relatorio(
        branch, cfg.base, len(commits), len(arquivos),
        sum(len(a.adicionadas) for a in arquivos),
        sum(a.removidas for a in arquivos),
        juntar(lista), rev.descartados, len(respostas),
        rev.do_cache, entrada, saida,
        tabela.custo(modelo_preco, Uso(entrada, saida)),
        guardados)
