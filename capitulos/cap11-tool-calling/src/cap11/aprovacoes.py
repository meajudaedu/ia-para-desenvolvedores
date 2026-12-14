"""Ações de escrita esperando um humano.

O modelo pede criar_pedido; o código só registra o pedido aqui.
Quem aprova é um gerente que não seja quem pediu. Ao aprovar, as
regras são conferidas de novo, porque o estoque e o cadastro podem
ter mudado entre o pedido e a aprovação.
"""
import json
import sqlite3
from datetime import date, datetime, timezone

from .ferramentas import CriarPedido, SemPermissao, validar_pedido
from .usuarios import USUARIOS, Usuario

ESQUEMA = """
CREATE TABLE IF NOT EXISTS aprovacoes (
    id INTEGER PRIMARY KEY,
    ferramenta TEXT NOT NULL,
    argumentos TEXT NOT NULL,
    pedido_por TEXT NOT NULL,
    situacao TEXT NOT NULL DEFAULT 'pendente',
    decidido_por TEXT,
    decidido_em TEXT,
    resultado TEXT
);
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY,
    instante TEXT NOT NULL,
    usuario TEXT NOT NULL,
    ferramenta TEXT NOT NULL,
    argumentos TEXT NOT NULL,
    erro INTEGER NOT NULL,
    resultado TEXT NOT NULL
);
"""


def preparar(erp: sqlite3.Connection) -> None:
    erp.executescript(ESQUEMA)


def registrar(erp, quem: Usuario, args: CriarPedido) -> int:
    cur = erp.execute(
        "INSERT INTO aprovacoes (ferramenta, argumentos,"
        " pedido_por) VALUES ('criar_pedido', ?, ?)",
        (args.model_dump_json(), quem.login))
    erp.commit()
    return cur.lastrowid


def pendentes(erp) -> list[sqlite3.Row]:
    return erp.execute(
        "SELECT id, argumentos, pedido_por FROM aprovacoes"
        " WHERE situacao = 'pendente' ORDER BY id").fetchall()


def _decidir(erp, numero: int, por: str, situacao: str,
             resultado: str) -> None:
    erp.execute(
        "UPDATE aprovacoes SET situacao = ?, decidido_por = ?,"
        " decidido_em = ?, resultado = ? WHERE id = ?",
        (situacao, por, datetime.now(timezone.utc).isoformat(),
         resultado, numero))
    erp.commit()


def _pendente(erp, numero: int, por: str):
    gerente = USUARIOS.get(por)
    if gerente is None or gerente.papel != "gerente":
        raise SemPermissao("só um gerente decide aprovações")
    linha = erp.execute(
        "SELECT argumentos, pedido_por, situacao FROM aprovacoes"
        " WHERE id = ?", (numero,)).fetchone()
    if linha is None or linha["situacao"] != "pendente":
        raise SemPermissao(
            f"aprovação {numero} não está pendente")
    if linha["pedido_por"] == por:
        raise SemPermissao("quem pediu não pode aprovar")
    return linha


def aprovar(erp, numero: int, por: str,
            hoje: date | None = None) -> int:
    """Cria o pedido de verdade e devolve o número dele."""
    linha = _pendente(erp, numero, por)
    args = CriarPedido.model_validate_json(linha["argumentos"])
    validar_pedido(erp, USUARIOS[linha["pedido_por"]], args)
    with erp:
        cur = erp.execute(
            "INSERT INTO pedidos (cliente_id, emissao, situacao)"
            " VALUES (?, ?, 'aberto')",
            (args.cliente_id, (hoje or date.today()).isoformat()))
        pedido = cur.lastrowid
        for item in args.itens:
            erp.execute(
                "INSERT INTO itens_pedido (pedido_id, sku,"
                " quantidade, preco) SELECT ?, sku, ?, preco"
                " FROM produtos WHERE sku = ?",
                (pedido, item.quantidade, item.sku))
    _decidir(erp, numero, por, "aprovado",
             json.dumps({"pedido": pedido}))
    return pedido


def recusar(erp, numero: int, por: str, motivo: str) -> None:
    _pendente(erp, numero, por)
    _decidir(erp, numero, por, "recusado", motivo)
