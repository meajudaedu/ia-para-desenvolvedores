"""A pilha de provedores de uma empresa: cache, roteador, rotas.

Cada camada cumpre o mesmo contrato (ProvedorLLM), então as
regras de negócio recebem a pilha como se fosse um provedor só.
"""
import time
from collections.abc import Callable, Sequence

from aurora_ia import Mensagem, Resposta

from .cache import CacheExato
from .empresas import Empresa
from .roteador import Disjuntor, Rota, Roteador

Fabrica = Callable[[dict], object]   # rota do YAML -> provedor


class Pilha:
    def __init__(self, empresa: Empresa, fabrica: Fabrica,
                 relogio: Callable[[], float] = time.monotonic
                 ) -> None:
        self.roteador = Roteador([
            Rota(r["nome"], fabrica(r), r["modelos"],
                 Disjuntor(relogio=relogio))
            for r in empresa.rotas])
        self.cache = (CacheExato(self.roteador, empresa.id,
                                 ttl=empresa.cache_horas * 3600)
                      if empresa.cache_horas else None)
        self.ultimas: list[tuple[str, Resposta]] = []

    def gerar(self, mensagens: Sequence[Mensagem], *,
              modelo: str, **opcoes) -> Resposta:
        topo = self.cache or self.roteador
        antes = self.cache.placar.acertos if self.cache else 0
        r = topo.gerar(mensagens, modelo=modelo, **opcoes)
        depois = self.cache.placar.acertos if self.cache else 0
        do_cache = depois > antes
        origem = "cache" if do_cache else self.roteador.ultima
        self.ultimas.append((origem, r))
        return r
