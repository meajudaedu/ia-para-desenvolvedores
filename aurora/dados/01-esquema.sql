-- ERP da Distribuidora Aurora (fictícia). Compatível com SQLite e PostgreSQL.

CREATE TABLE clientes (
    id            INTEGER PRIMARY KEY,
    razao_social  TEXT NOT NULL,
    cidade        TEXT NOT NULL,
    uf            CHAR(2) NOT NULL,
    segmento      TEXT NOT NULL,
    vendedor      TEXT NOT NULL,
    limite_credito NUMERIC(12, 2) NOT NULL CHECK (limite_credito >= 0)
);

CREATE TABLE produtos (
    sku        TEXT PRIMARY KEY,
    descricao  TEXT NOT NULL,
    unidade    TEXT NOT NULL,
    preco      NUMERIC(12, 2) NOT NULL CHECK (preco > 0),
    categoria  TEXT NOT NULL
);

CREATE TABLE estoque (
    sku        TEXT NOT NULL REFERENCES produtos (sku),
    deposito   TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade >= 0),
    PRIMARY KEY (sku, deposito)
);

CREATE TABLE pedidos (
    id          INTEGER PRIMARY KEY,
    cliente_id  INTEGER NOT NULL REFERENCES clientes (id),
    emissao     DATE NOT NULL,
    situacao    TEXT NOT NULL CHECK (situacao IN ('aberto', 'faturado', 'entregue', 'cancelado'))
);

CREATE TABLE itens_pedido (
    pedido_id   INTEGER NOT NULL REFERENCES pedidos (id),
    sku         TEXT NOT NULL REFERENCES produtos (sku),
    quantidade  INTEGER NOT NULL CHECK (quantidade > 0),
    preco       NUMERIC(12, 2) NOT NULL CHECK (preco > 0),
    PRIMARY KEY (pedido_id, sku)
);

-- Contas a receber (R) e a pagar (P)
CREATE TABLE titulos (
    id          INTEGER PRIMARY KEY,
    tipo        CHAR(1) NOT NULL CHECK (tipo IN ('R', 'P')),
    pessoa      TEXT NOT NULL,
    vencimento  DATE NOT NULL,
    valor       NUMERIC(12, 2) NOT NULL CHECK (valor > 0),
    situacao    TEXT NOT NULL CHECK (situacao IN ('aberto', 'pago', 'atrasado'))
);
