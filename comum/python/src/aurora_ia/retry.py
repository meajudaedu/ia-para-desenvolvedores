"""Repetição com backoff exponencial e jitter (capítulo 9)."""
import random
import time
from collections.abc import Callable

from .provedores import ErroTransitorio


def com_retry[T](
    chamada: Callable[[], T],
    *,
    tentativas: int = 4,
    espera_base: float = 0.5,
    espera_max: float = 8.0,
    dormir: Callable[[float], None] = time.sleep,
    sortear: Callable[[float, float], float] = random.uniform,
) -> T:
    """Executa `chamada` e repete só quando o erro é transitório.

    O limite da espera dobra a cada tentativa (0,5 s, 1 s, 2 s...)
    até `espera_max`. A espera real é sorteada entre zero e esse
    limite (jitter), para que muitos clientes não voltem todos ao
    mesmo tempo. Se o provedor mandou Retry-After, a espera nunca
    é menor que o valor pedido.
    """
    if tentativas < 1:
        raise ValueError("tentativas deve ser pelo menos 1")
    for tentativa in range(1, tentativas + 1):
        try:
            return chamada()
        except ErroTransitorio as erro:
            if tentativa == tentativas:
                raise
            limite = min(espera_max,
                         espera_base * 2 ** (tentativa - 1))
            espera = sortear(0, limite)
            if erro.espera_sugerida is not None:
                espera = max(espera, erro.espera_sugerida)
            dormir(espera)
    raise AssertionError("inalcançável")
