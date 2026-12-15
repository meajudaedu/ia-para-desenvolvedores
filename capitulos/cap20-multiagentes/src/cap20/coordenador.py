"""O supervisor da equipe, escrito em código.

O coordenador não é um modelo. Ele decide a ordem (analista,
desenvolvedor, testador, revisor), escreve a tarefa de cada
especialista com o que ele precisa saber, faz os commits, roda os
testes por conta própria em vez de acreditar no relato, devolve o
trabalho quando algo falha e para quando acabam as rodadas ou o
orçamento. O resultado é um ramo pronto para uma pessoa revisar.
"""
import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import repo as git
from .agente import Entrega, Orcamento, trabalhar
from .oficina import Oficina
from .papeis import ANALISTA, DESENVOLVEDOR, REVISOR, TESTADOR

PERMITIDOS = ("docs/demandas/", "src/", "tests/")


@dataclass
class Estado:
    demanda: str
    ramo: str
    base: str = ""
    rodada: int = 1
    etapa: str = "início"
    criterios: list[str] = field(default_factory=list)
    duvidas: list[str] = field(default_factory=list)
    commits: list[str] = field(default_factory=list)
    pendencias: list[str] = field(default_factory=list)
    situacao: str = "em andamento"
    verificacoes: dict = field(default_factory=dict)


class Coordenador:
    def __init__(self, repo: Path, demanda: str, pedido: str,
                 provedores, pasta: Path, max_rodadas: int = 2,
                 tokens: int = 30_000, mostrar=print) -> None:
        self.repo, self.pedido = repo, pedido
        self.provedores = provedores    # (papel, rodada) -> prov.
        self.pasta = pasta
        self.max_rodadas = max_rodadas
        self.orcamento = Orcamento(tokens)
        self.mostrar = mostrar
        self.estado = Estado(demanda, f"demanda/{demanda}")
        pasta.mkdir(parents=True, exist_ok=True)

    # registro: estado atual em JSON e rastro em JSONL
    def _salvar(self, etapa: str) -> None:
        self.estado.etapa = etapa
        (self.pasta / "estado.json").write_text(json.dumps(
            asdict(self.estado), ensure_ascii=False, indent=2))

    def _rastro(self, papel: str, **dados) -> None:
        linha = {"quando": round(time.time(), 3), "papel": papel,
                 "rodada": self.estado.rodada, **dados}
        with open(self.pasta / "rastro.jsonl", "a") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")

    def _chamar(self, papel, tarefa: str) -> Entrega:
        self._salvar(papel.nome)
        e = trabalhar(
            papel, tarefa,
            self.provedores(papel.nome, self.estado.rodada),
            Oficina(self.repo, papel), self.orcamento,
            registrar=lambda **d: self._rastro(papel.nome, **d))
        self._rastro(papel.nome, evento="fim", parada=e.parada,
                     passos=e.passos, recusas=e.recusas)
        return e

    def _commit(self, papel: str, resumo: str) -> str:
        c = git.commitar(self.repo, resumo, self.estado.demanda,
                         papel, self.estado.rodada)
        if c:
            self.estado.commits.append(c)
            self._rastro(papel, evento="commit", commit=c)
        return f"commit {c}" if c else "sem commit"

    def _parar(self, motivo: str) -> Estado:
        self.estado.situacao = f"parada: {motivo}"
        self._salvar("parada")
        self.mostrar(f"situação: {self.estado.situacao}")
        return self.estado

    def executar(self) -> Estado:
        est = self.estado
        est.base = git.criar_ramo(self.repo, est.ramo)
        self.mostrar(f"ramo {est.ramo} a partir de main "
                     f"({est.base})")
        e = self._chamar(ANALISTA, f"Demanda {est.demanda}: "
                         f"{self.pedido}")
        if e.dados is None:
            return self._parar(f"analista: {e.parada}")
        est.criterios = e.dados["criterios"]
        est.duvidas = e.dados["duvidas"]
        c = self._commit("analista", f"{est.demanda}: requisitos")
        self.mostrar(f"[1] analista: {len(est.criterios)} "
                     f"critérios, {len(est.duvidas)} dúvidas; "
                     f"{c}")
        while est.rodada <= self.max_rodadas:
            if not self._rodada():
                if self.orcamento.gastos > self.orcamento.tokens:
                    return self._parar("orçamento esgotado")
                est.rodada += 1
                continue
            return self._concluir()
        return self._parar(f"{self.max_rodadas} rodadas sem "
                           "testes passando e revisão aprovada")

    def _rodada(self) -> bool:
        est, n = self.estado, self.estado.rodada
        requisitos = "\n".join(est.criterios)
        pendencias = "\n".join(est.pendencias) or "nenhuma"
        e = self._chamar(DESENVOLVEDOR, (
            f"Demanda {est.demanda}, rodada {n}.\nCritérios:\n"
            f"{requisitos}\nPendências da rodada anterior:\n"
            f"{pendencias}"))
        if e.dados is None:
            self.mostrar(f"[{n}] desenvolvedor: {e.parada}")
            return False
        c = self._commit("desenvolvedor", e.dados["resumo"])
        recusas = len(e.recusas)
        self.mostrar(f"[{n}] desenvolvedor: {c}" + (
            f"; {recusas} recusa(s)" if recusas else ""))
        e = self._chamar(TESTADOR, (
            f"Demanda {est.demanda}, rodada {n}. Critérios:\n"
            f"{requisitos}\nArquivo de testes: tests/test_"
            f"{est.demanda.lower().replace('-', '')}.py"))
        if e.dados is None:
            self.mostrar(f"[{n}] testador: {e.parada}")
            return False
        self._commit("testador", f"{est.demanda}: testes dos "
                     "critérios de aceitação")
        passou, saida = git.rodar_testes(self.repo)
        diz = "passou" if e.dados["passou"] else "falhou"
        self.mostrar(f"[{n}] testador diz que {diz}; testes do "
                     f"coordenador: {saida.splitlines()[-1]}")
        if e.dados["passou"] != passou:
            self._rastro("coordenador", evento="divergência",
                         relato=e.dados["passou"], real=passou)
        if not passou:
            est.pendencias = [f"Testes falhando:\n{saida}"]
            return False
        e = self._chamar(REVISOR, (
            f"Demanda {est.demanda}, rodada {n}. Critérios:\n"
            f"{requisitos}\nRevise o diff do ramo {est.ramo}."))
        if e.dados is None:
            self.mostrar(f"[{n}] revisor: {e.parada}")
            return False
        comentarios = e.dados["comentarios"]
        decisao = "aprovado" if e.dados["aprovado"] else (
            "pede mudanças")
        self.mostrar(f"[{n}] revisor: {decisao} "
                     f"({len(comentarios)} comentários)")
        # reprovado: viram a tarefa da próxima rodada;
        # aprovado: viram notas para quem revisar o ramo
        est.pendencias = comentarios
        self._rastro("revisor", evento="decisão",
                     aprovado=e.dados["aprovado"],
                     comentarios=comentarios)
        return e.dados["aprovado"]

    def _concluir(self) -> Estado:
        """Confere tudo de novo, sem acreditar em ninguém."""
        est = self.estado
        arquivos = git.arquivos_do_ramo(self.repo)
        testes = " ".join(
            (self.repo / a).read_text() for a in arquivos
            if a.startswith("tests/")
            and (self.repo / a).exists())
        ids = [m.group(1) for c in est.criterios
               if (m := re.match(r"(CA-\d+)", c))]
        faltam = [i for i in ids if "test_" + i.lower().replace(
            "-", "_") not in testes]
        passou, _ = git.rodar_testes(self.repo)
        main = git.git(self.repo, "rev-parse", "--short", "main")
        est.verificacoes = {
            "main intacta": main == est.base,
            "só arquivos permitidos": all(
                a.startswith(PERMITIDOS) for a in arquivos),
            "testes passam": passou,
            "critérios cobertos": bool(ids) and not faltam,
        }
        for nome, ok in est.verificacoes.items():
            self._rastro("coordenador", evento="verificação",
                         nome=nome, ok=ok)
        if not all(est.verificacoes.values()):
            falhas = [n for n, ok in est.verificacoes.items()
                      if not ok]
            return self._parar("verificação falhou: "
                               + ", ".join(falhas))
        self.mostrar("verificações: " + "; ".join(
            est.verificacoes) + f" ({', '.join(ids)})")
        est.situacao = "pronta para revisão humana"
        self._salvar("concluída")
        self.mostrar(f"situação: {est.situacao} no ramo "
                     f"{est.ramo}")
        return est
