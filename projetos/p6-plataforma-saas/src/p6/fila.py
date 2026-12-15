"""A fila de trabalhos no PostgreSQL da plataforma.

Pegar é a única operação que cruza empresas (função
`pegar_trabalho`, do papel da fila). Concluir e falhar já correm
dentro da empresa do trabalho, sob a política de linha.
"""
from dataclasses import dataclass

from .banco import Banco

TENTATIVAS = 3


@dataclass(frozen=True)
class Trabalho:
    id: int
    empresa: str
    tipo: str
    chamado_id: int | None
    tentativas: int


def pegar(banco: Banco, prazo_s: int = 60) -> Trabalho | None:
    with banco.sem_empresa() as con:
        linha = con.execute(
            "SELECT * FROM pegar_trabalho(make_interval("
            "secs => %s))", (prazo_s,)).fetchone()
    return Trabalho(**linha) if linha else None


def concluir(banco: Banco, t: Trabalho) -> None:
    with banco.da_empresa(t.empresa) as con:
        con.execute("UPDATE trabalhos SET situacao = 'feito',"
                    " erro = NULL WHERE id = %s", (t.id,))


def falhar(banco: Banco, t: Trabalho, erro: str) -> str:
    """Volta para a fila ou, na terceira tentativa, desiste."""
    situacao = ("desistiu" if t.tentativas >= TENTATIVAS
                else "pendente")
    with banco.da_empresa(t.empresa) as con:
        con.execute("UPDATE trabalhos SET situacao = %s,"
                    " erro = %s, ate = NULL WHERE id = %s",
                    (situacao, erro[:500], t.id))
    return situacao


def contar(banco: Banco, empresa: str) -> dict[str, int]:
    with banco.da_empresa(empresa) as con:
        return {l["situacao"]: l["n"] for l in con.execute(
            "SELECT situacao, count(*) AS n FROM trabalhos"
            " GROUP BY situacao")}
