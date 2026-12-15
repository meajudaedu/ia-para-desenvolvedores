"""A recusa que a API transforma em código HTTP."""


class Recusada(Exception):
    def __init__(self, status: int, motivo: str) -> None:
        super().__init__(motivo)
        self.status, self.motivo = status, motivo
