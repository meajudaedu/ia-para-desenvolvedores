"""Cache exato e cache semântico, como camadas do provedor.

Os dois cumprem o contrato ProvedorLLM e embrulham outro
provedor. O escopo (a empresa) entra em toda chave: uma resposta
de uma empresa nunca serve a outra.
"""
import hashlib
import json
import sqlite3
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass

import numpy as np
from aurora_ia import Mensagem, Resposta


def chave_exata(escopo: str, modelo: str,
                mensagens: Sequence[Mensagem],
                opcoes: dict) -> str:
    """Tudo o que muda a resposta entra na chave."""
    partes = {
        "escopo": escopo, "modelo": modelo,
        "mensagens": [
            [m.papel, m.conteudo,
             [hashlib.sha256(a.dados).hexdigest()
              for a in m.anexos]] for m in mensagens],
        "opcoes": {k: v for k, v in opcoes.items()
                   if k != "ferramentas"},
        "ferramentas": [f.nome for f in
                        opcoes.get("ferramentas", ())],
    }
    texto = json.dumps(partes, sort_keys=True, default=str,
                       ensure_ascii=False)
    return hashlib.sha256(texto.encode()).hexdigest()


@dataclass
class Placar:
    acertos: int = 0
    faltas: int = 0


class CacheExato:
    def __init__(self, provedor, escopo: str,
                 caminho: str = ":memory:", ttl: float = 3600,
                 relogio: Callable[[], float] = time.time
                 ) -> None:
        self.provedor, self.escopo = provedor, escopo
        self.ttl, self.relogio = ttl, relogio
        self.placar = Placar()
        self.db = sqlite3.connect(caminho)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS cache (chave TEXT"
            " PRIMARY KEY, resposta TEXT, gravado REAL)")

    def gerar(self, mensagens: Sequence[Mensagem], *,
              modelo: str, **opcoes) -> Resposta:
        chave = chave_exata(self.escopo, modelo, mensagens,
                            opcoes)
        linha = self.db.execute(
            "SELECT resposta, gravado FROM cache WHERE chave=?",
            (chave,)).fetchone()
        if linha and self.relogio() - linha[1] < self.ttl:
            self.placar.acertos += 1
            dados = json.loads(linha[0])
            # Do cache: nenhum token gasto agora.
            return Resposta(**dados | {
                "tokens_entrada": 0, "tokens_saida": 0,
                "tokens_cache": 0, "chamadas": ()})
        self.placar.faltas += 1
        r = self.provedor.gerar(mensagens, modelo=modelo,
                                **opcoes)
        if r.motivo_parada == "fim" and not r.chamadas:
            dados = asdict(r) | {"itens_do_provedor": ()}
            with self.db:
                self.db.execute(
                    "INSERT OR REPLACE INTO cache VALUES"
                    " (?, ?, ?)", (chave, json.dumps(dados),
                                   self.relogio()))
        return r


class CacheSemantico:
    """Reaproveita a resposta de uma pergunta parecida.

    Só a última mensagem do usuário vira vetor; o resto (escopo,
    modelo e instruções) precisa ser idêntico.
    """

    def __init__(self, provedor, escopo: str, embedder,
                 limiar: float) -> None:
        self.provedor, self.escopo = provedor, escopo
        self.embedder, self.limiar = embedder, limiar
        self.placar = Placar()
        # (contexto, vetor, pergunta, resposta)
        self.itens: list[tuple[str, np.ndarray, str,
                               Resposta]] = []
        self.ultimo: tuple[float, str] | None = None

    def gerar(self, mensagens: Sequence[Mensagem], *,
              modelo: str, **opcoes) -> Resposta:
        *antes, pergunta = mensagens
        contexto = chave_exata(self.escopo, modelo, antes,
                               opcoes)
        v = self.embedder.vetorizar([pergunta.conteudo],
                                    "consulta")[0]
        candidatos = [(float(v @ w), texto, r)
                      for c, w, texto, r in self.itens
                      if c == contexto]
        if candidatos:
            nota, texto, r = max(candidatos, key=lambda x: x[0])
            self.ultimo = (nota, texto)
            if nota >= self.limiar:
                self.placar.acertos += 1
                return r
        self.placar.faltas += 1
        r = self.provedor.gerar(mensagens, modelo=modelo,
                                **opcoes)
        if r.motivo_parada == "fim":
            self.itens.append((contexto, v, pergunta.conteudo, r))
        return r
