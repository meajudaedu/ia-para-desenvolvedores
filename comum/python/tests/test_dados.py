from aurora_ia.dados import banco_aurora


def test_banco_da_aurora_carrega_com_integridade():
    db = banco_aurora()
    db.execute("PRAGMA foreign_keys = ON")
    assert db.execute("SELECT count(*) FROM clientes").fetchone()[0] == 12
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_total_dos_pedidos_abertos_sai_dos_itens():
    db = banco_aurora()
    total = db.execute(
        """SELECT round(sum(i.quantidade * i.preco), 2) FROM itens_pedido i
           JOIN pedidos p ON p.id = i.pedido_id WHERE p.situacao = 'aberto'""").fetchone()[0]
    assert total > 0
