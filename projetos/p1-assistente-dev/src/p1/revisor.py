"""Revisão com modelo, um arquivo por chamada.

O modelo comenta; o código confere. Um comentário só chega ao
pull request se apontar uma linha que a branch acrescentou. As
respostas ficam num cache pelo hash da chamada: um novo push sem
mudança no arquivo não paga a revisão de novo.
"""
import hashlib
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from aurora_ia import Mensagem, Resposta
from cap07.biblioteca import carregar, renderizar
from pydantic import BaseModel, ValidationError

from .apontamentos import Apontamento
from .diff import ArquivoAlterado

PROMPT = carregar("revisar-branch", 1)
MAX_LINHAS_POR_ARQUIVO = 300


class Achado(BaseModel):
    linha: int
    severidade: Literal["alta", "media", "baixa"]
    problema: str
    sugestao: str


class Revisao(BaseModel):
    achados: list[Achado]


@dataclass
class Resultado:
    apontamentos: list[Apontamento] = field(default_factory=list)
    descartados: list[str] = field(default_factory=list)
    respostas: list[Resposta] = field(default_factory=list)
    do_cache: int = 0


class Cache:
    def __init__(self, caminho: Path | str = ":memory:") -> None:
        self.db = sqlite3.connect(caminho)
        self.db.execute("CREATE TABLE IF NOT EXISTS revisoes "
                        "(chave TEXT PRIMARY KEY, texto TEXT)")

    def ler(self, k: str) -> str | None:
        linha = self.db.execute("SELECT texto FROM revisoes WHERE "
                                "chave = ?", (k,)).fetchone()
        return linha[0] if linha else None

    def gravar(self, k: str, texto: str) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO revisoes "
                            "VALUES (?, ?)", (k, texto))


def _chave(modelo: str, mensagens: list[Mensagem]) -> str:
    bruto = "\x1f".join([PROMPT.sha256, modelo,
                         *(m.conteudo for m in mensagens)])
    return hashlib.sha256(bruto.encode()).hexdigest()


def revisar(arquivos: list[ArquivoAlterado], descricao: str,
            provedor, modelo: str, cache: Cache) -> Resultado:
    res = Resultado()
    for arq in arquivos:
        if not arq.caminho.endswith(".py") or not arq.adicionadas:
            continue
        if len(arq.adicionadas) > MAX_LINHAS_POR_ARQUIVO:
            res.descartados.append(
                f"{arq.caminho}: grande demais para revisar "
                "com o modelo")
            continue
        msgs = renderizar(PROMPT, descricao=descricao,
                          diff=arq.numerado())
        revisao = _perguntar(msgs, provedor, modelo, cache, res)
        if revisao is None:
            res.descartados.append(
                f"{arq.caminho}: resposta fora do formato, "
                "mesmo após correção")
            continue
        _ancorar(arq, revisao, res)
    return res


def _perguntar(msgs, provedor, modelo, cache, res):
    k = _chave(modelo, msgs)
    if (guardado := cache.ler(k)) is not None:
        res.do_cache += 1
        return Revisao.model_validate_json(guardado)
    for _ in range(2):           # uma correção, no máximo
        r = provedor.gerar(msgs, modelo=modelo,
                           max_tokens=PROMPT.max_tokens)
        res.respostas.append(r)
        try:
            revisao = Revisao.model_validate_json(r.texto)
        except ValidationError as e:
            msgs = [*msgs, r.como_mensagem(), Mensagem(
                "user", "O JSON não passou na validação "
                f"({e.error_count()} erro(s)). "
                "Devolva só o JSON.")]
            continue
        cache.gravar(k, r.texto)
        return revisao
    return None


NIVEL = {"alta": "atencao", "media": "atencao", "baixa": "info"}


def _ancorar(arq: ArquivoAlterado, revisao: Revisao,
             res: Resultado) -> None:
    novas = arq.adicionadas
    for a in revisao.achados:
        if a.linha not in novas:
            res.descartados.append(
                f"{arq.caminho}:{a.linha}: linha fora do diff "
                f"({a.problema})")
            continue
        res.apontamentos.append(Apontamento(
            "modelo", NIVEL[a.severidade],
            f"modelo-{a.severidade}", arq.caminho, a.linha,
            a.problema, a.sugestao))
