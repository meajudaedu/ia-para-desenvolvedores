"""Roteamento com reserva (fallback) e disjuntor.

O roteador cumpre o mesmo contrato de um provedor (ProvedorLLM).
Quem chama passa um nome lógico de modelo ("extracao"); cada rota
traduz esse nome para o modelo físico do seu provedor.
"""
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from aurora_ia import (ErroPermanente, ErroTransitorio,
                       Mensagem, Resposta)

# Erros permanentes que são da rota, não do pedido: trocar de
# provedor resolve. 400 e 422 são do pedido e sobem direto.
DA_ROTA = frozenset({401, 403, 404, 429})


@dataclass
class Disjuntor:
    """Fecha o caminho de uma rota que está falhando.

    fechado: passa tudo; aberto: não passa nada por `pausa`
    segundos; depois, meio aberto: deixa uma tentativa passar.
    """

    limite: int = 3
    pausa: float = 30.0
    relogio: Callable[[], float] = time.monotonic
    falhas: int = 0
    aberto_em: float | None = None

    @property
    def estado(self) -> str:
        if self.aberto_em is None:
            return "fechado"
        if self.relogio() - self.aberto_em < self.pausa:
            return "aberto"
        return "meio aberto"

    def permite(self) -> bool:
        return self.estado != "aberto"

    def sucesso(self) -> None:
        self.falhas, self.aberto_em = 0, None

    def falha(self) -> None:
        self.falhas += 1
        if self.estado == "meio aberto" or (
                self.falhas >= self.limite):
            self.aberto_em = self.relogio()


@dataclass
class Rota:
    nome: str
    provedor: object             # qualquer ProvedorLLM
    modelos: dict[str, str]      # nome lógico -> modelo físico
    disjuntor: Disjuntor = field(default_factory=Disjuntor)


class TodasAsRotasFalharam(ErroTransitorio):
    pass


class Roteador:
    nome = "roteador"

    def __init__(self, rotas: Sequence[Rota]) -> None:
        self.rotas = list(rotas)
        self.ultima: str | None = None
        self.eventos: list[str] = []

    def gerar(self, mensagens: Sequence[Mensagem], *,
              modelo: str, **opcoes) -> Resposta:
        motivos = []
        for rota in self.rotas:
            fisico = rota.modelos.get(modelo)
            if fisico is None:
                continue          # rota não oferece esse modelo
            if not rota.disjuntor.permite():
                motivos.append(f"{rota.nome}: disjuntor aberto")
                self.eventos.append(
                    f"{rota.nome}: pulada (disjuntor aberto)")
                continue
            try:
                r = rota.provedor.gerar(mensagens, modelo=fisico,
                                        **opcoes)
            except ErroTransitorio as e:
                motivo = f"{rota.nome}: {e.status or 'rede'}"
            except ErroPermanente as e:
                if e.status not in DA_ROTA:
                    raise
                motivo = f"{rota.nome}: {e.status}"
            else:
                rota.disjuntor.sucesso()
                self.ultima = rota.nome
                self.eventos.append(f"{rota.nome} respondeu")
                return r
            rota.disjuntor.falha()
            motivos.append(motivo)
            self.eventos.append(
                f"{motivo} (disjuntor {rota.disjuntor.estado})")
        motivo = "; ".join(motivos) or f"nenhuma rota: {modelo}"
        raise TodasAsRotasFalharam(motivo)
