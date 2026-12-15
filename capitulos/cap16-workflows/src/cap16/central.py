"""A central de atendimento, que recebe o chamado já triado.

Aqui ela é uma tabela no mesmo banco, para o laboratório rodar
sem nada externo. O que importa é o contrato: cada
encaminhamento leva uma chave, e a mesma chave duas vezes não
cria dois registros. É a mesma ideia do Idempotency-Key das
APIs de pagamento.
"""
import sqlite3

from aurora_ia import ErroTransitorio


class CentralLocal:
    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def encaminhar(self, chave: str, fila: str, prioridade: str,
                   agora: float) -> bool:
        """Devolve True se criou, False se a chave já existia."""
        with self.con:
            cur = self.con.execute(
                "INSERT INTO encaminhamentos"
                " (chave, fila, prioridade, em)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT (chave) DO NOTHING",
                (chave, fila, prioridade, agora))
        return cur.rowcount == 1


class CentralInstavel(CentralLocal):
    """Falha nas primeiras chamadas, para testar as repetições."""

    def __init__(self, con: sqlite3.Connection, falhas: int):
        super().__init__(con)
        self.falhas = falhas

    def encaminhar(self, chave, fila, prioridade, agora):
        if self.falhas > 0:
            self.falhas -= 1
            raise ErroTransitorio("central fora do ar (simulado)")
        return super().encaminhar(chave, fila, prioridade, agora)
