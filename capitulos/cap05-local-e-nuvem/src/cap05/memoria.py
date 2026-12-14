"""Estimativa da memória necessária para rodar um modelo localmente."""


def memoria_pesos_gb(parametros_bilhoes: float, bits: int) -> float:
    """Só os pesos: parâmetros x bits / 8 bits por byte."""
    return round(parametros_bilhoes * 1e9 * bits / 8 / 1024**3, 1)


def memoria_total_gb(parametros_bilhoes: float, bits: int,
                     folga: float = 0.2) -> float:
    """Pesos mais uma folga para o cache de contexto e o programa.

    A folga real depende do contexto e do motor de inferência;
    20% é ponto de partida para contextos curtos, não garantia.
    """
    pesos = memoria_pesos_gb(parametros_bilhoes, bits)
    return round(pesos * (1 + folga), 1)
