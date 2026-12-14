import pytest

from aurora_ia import ErroPermanente, ErroTransitorio, com_retry


class Contador:
    """Chamada falsa: falha com os erros da lista e depois devolve "ok"."""

    def __init__(self, *erros: Exception) -> None:
        self.erros = list(erros)
        self.vezes = 0

    def __call__(self) -> str:
        self.vezes += 1
        if self.erros:
            raise self.erros.pop(0)
        return "ok"


def sem_jitter(_minimo: float, maximo: float) -> float:
    return maximo  # sorteio fixo no limite, para o teste saber a espera exata


def test_sucesso_sem_espera():
    esperas: list[float] = []
    chamada = Contador()
    assert com_retry(chamada, dormir=esperas.append) == "ok"
    assert chamada.vezes == 1 and esperas == []


def test_repete_transitorio_dobrando_espera():
    esperas: list[float] = []
    chamada = Contador(ErroTransitorio("429"), ErroTransitorio("503"), ErroTransitorio("timeout"))
    assert com_retry(chamada, dormir=esperas.append, sortear=sem_jitter) == "ok"
    assert chamada.vezes == 4
    assert esperas == [0.5, 1.0, 2.0]


def test_espera_respeita_maximo():
    esperas: list[float] = []
    chamada = Contador(*[ErroTransitorio("503") for _ in range(5)])
    com_retry(chamada, tentativas=6, espera_max=1.5, dormir=esperas.append, sortear=sem_jitter)
    assert max(esperas) == 1.5


def test_respeita_retry_after():
    esperas: list[float] = []
    chamada = Contador(ErroTransitorio("429", status=429, espera_sugerida=20))
    com_retry(chamada, dormir=esperas.append)
    assert esperas == [20]


def test_desiste_na_ultima_tentativa():
    chamada = Contador(*[ErroTransitorio("503") for _ in range(4)])
    with pytest.raises(ErroTransitorio):
        com_retry(chamada, tentativas=4, dormir=lambda _s: None)
    assert chamada.vezes == 4


def test_erro_permanente_nao_repete():
    chamada = Contador(ErroPermanente("401: chave inválida", status=401))
    with pytest.raises(ErroPermanente):
        com_retry(chamada, dormir=lambda _s: None)
    assert chamada.vezes == 1
