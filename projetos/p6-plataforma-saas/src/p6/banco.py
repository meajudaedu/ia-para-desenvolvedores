"""O banco da plataforma: PostgreSQL com segurança por linha.

Todas as empresas dividem as mesmas tabelas. Quem separa uma da
outra é o próprio banco: cada tabela tem a coluna `empresa` e
uma política de linha que só deixa a sessão ver e gravar as
linhas da empresa marcada em `app.empresa`. A marca vale só
para a transação (`set_config(..., true)`), então uma conexão
devolvida ao conjunto não leva a empresa anterior junto.

Três papéis, três senhas:

    dono       cria as tabelas (só na migração)
    app        o serviço; não é superusuário e não fura a política
    painel     só lê o consumo, de todas as empresas

A única coisa que cruza empresas é `pegar_trabalho`, a função da
fila, que pertence a um papel sem login e só mexe em `trabalhos`.
"""
import hashlib
import os
import queue
import secrets
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import dict_row

APP, PAINEL, FILA = ("plataforma_app", "plataforma_painel",
                     "plataforma_fila")
TABELAS = ("consumo", "chamados", "rascunhos", "envios",
           "trabalhos")
EMPRESA = ("empresa text NOT NULL"
           " DEFAULT current_setting('app.empresa')")

ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS consumo (
    id bigserial PRIMARY KEY,
    {EMPRESA},
    momento timestamptz NOT NULL,
    servico text NOT NULL,        -- rh, atendimento, erp
    usuario text NOT NULL,
    situacao text NOT NULL,
    modelo text NOT NULL,
    tokens_entrada integer NOT NULL,
    tokens_saida integer NOT NULL,
    custo_usd numeric(12, 6) NOT NULL,
    tabela text NOT NULL,
    versao text NOT NULL
);
CREATE INDEX IF NOT EXISTS consumo_empresa_momento
    ON consumo (empresa, momento);
CREATE TABLE IF NOT EXISTS chamados (
    id bigserial PRIMARY KEY,
    {EMPRESA},
    referencia text NOT NULL,
    cliente text NOT NULL,
    texto text NOT NULL,
    recebido_em timestamptz NOT NULL DEFAULT now(),
    UNIQUE (empresa, referencia)
);
CREATE TABLE IF NOT EXISTS rascunhos (
    chamado_id bigint PRIMARY KEY REFERENCES chamados,
    {EMPRESA},
    situacao text NOT NULL,
    texto text,
    fontes jsonb NOT NULL DEFAULT '[]',
    alertas jsonb NOT NULL DEFAULT '[]',
    prompt text NOT NULL,
    gerado_em timestamptz NOT NULL DEFAULT now(),
    decisao text CHECK (decisao IN ('aprovado', 'descartado')),
    decidido_por text
);
CREATE TABLE IF NOT EXISTS envios (
    chamado_id bigint PRIMARY KEY REFERENCES chamados,
    {EMPRESA},
    texto text NOT NULL,
    aprovado_por text NOT NULL,
    enviado_em timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS trabalhos (
    id bigserial PRIMARY KEY,
    {EMPRESA},
    tipo text NOT NULL,
    chamado_id bigint REFERENCES chamados,
    situacao text NOT NULL DEFAULT 'pendente' CHECK (situacao IN
        ('pendente', 'em_andamento', 'feito', 'desistiu')),
    tentativas integer NOT NULL DEFAULT 0,
    ate timestamptz,
    erro text,
    criado_em timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS trabalhos_pendentes
    ON trabalhos (id) WHERE situacao IN ('pendente', 'em_andamento');
"""

# O envio só existe se o mesmo atendente aprovou o rascunho: a
# regra do Projeto 4, agora no PostgreSQL. Roda com o papel de
# quem insere, então também só enxerga rascunhos da empresa.
GATILHO = """
CREATE OR REPLACE FUNCTION envio_so_aprovado() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM rascunhos r
                   WHERE r.chamado_id = NEW.chamado_id
                     AND r.decisao = 'aprovado'
                     AND r.decidido_por = NEW.aprovado_por) THEN
        RAISE EXCEPTION 'envio sem aprovação do atendente';
    END IF;
    RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS envio_so_aprovado ON envios;
CREATE TRIGGER envio_so_aprovado BEFORE INSERT ON envios
    FOR EACH ROW EXECUTE FUNCTION envio_so_aprovado();
"""

POLITICA = """
ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;
ALTER TABLE {t} FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS da_empresa ON {t};
CREATE POLICY da_empresa ON {t} TO {app}
    USING (empresa = current_setting('app.empresa', true))
    WITH CHECK (empresa = current_setting('app.empresa', true));
"""

# Pega o próximo trabalho de qualquer empresa. SKIP LOCKED deixa
# dois trabalhadores rodarem juntos sem pegar o mesmo; o prazo
# (`ate`) devolve à fila o trabalho de quem caiu no meio. Na
# terceira tentativa vencida, desiste.
FUNCAO_FILA = """
CREATE OR REPLACE FUNCTION pegar_trabalho(prazo interval)
RETURNS TABLE (id bigint, empresa text, tipo text,
               chamado_id bigint, tentativas integer)
LANGUAGE sql SECURITY DEFINER SET search_path = {esquema}
AS $$
    UPDATE trabalhos SET situacao = 'desistiu',
           erro = 'prazo vencido três vezes'
     WHERE situacao = 'em_andamento' AND ate < now()
       AND trabalhos.tentativas >= 3;
    UPDATE trabalhos t
       SET situacao = 'em_andamento',
           tentativas = t.tentativas + 1, ate = now() + prazo
     WHERE t.id = (SELECT p.id FROM trabalhos p
                    WHERE p.situacao = 'pendente'
                       OR (p.situacao = 'em_andamento'
                           AND p.ate < now())
                    ORDER BY p.id
                    FOR UPDATE SKIP LOCKED LIMIT 1)
    RETURNING t.id, t.empresa, t.tipo, t.chamado_id,
              t.tentativas;
$$;
"""


def _papel(cur, nome: str, senha: str | None) -> None:
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s",
                (nome,))
    acao = "ALTER" if cur.fetchone() else "CREATE"
    opcoes = ("NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE")
    if senha is None:
        cur.execute(sql.SQL(f"{acao} ROLE {{}} NOLOGIN BYPASSRLS")
                    .format(sql.Identifier(nome)))
        return
    cur.execute(sql.SQL(f"{acao} ROLE {{}} LOGIN {opcoes}"
                        " PASSWORD {}").format(
        sql.Identifier(nome), sql.Literal(senha)))


def migrar(url_dono: str, url_app: str, url_painel: str,
           esquema: str = "plataforma") -> None:
    """Cria esquema, tabelas, políticas e papéis. Idempotente."""
    app = conninfo_to_dict(url_app)
    painel = conninfo_to_dict(url_painel)
    e = sql.Identifier(esquema)
    with psycopg.connect(url_dono, autocommit=True) as con:
        cur = con.cursor()
        cur.execute("SELECT pg_advisory_lock(26)")  # uma por vez
        _papel(cur, app["user"], app["password"])
        _papel(cur, painel["user"], painel["password"])
        _papel(cur, FILA, None)
        cur.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}")
                    .format(e))
        cur.execute(sql.SQL("SET search_path = {}").format(e))
        cur.execute(ESQUEMA)
        cur.execute(GATILHO)
        for t in TABELAS:
            cur.execute(POLITICA.format(t=t, app=app["user"]))
        cur.execute(sql.SQL(
            "DROP POLICY IF EXISTS painel ON consumo;"
            " CREATE POLICY painel ON consumo FOR SELECT TO {}"
            " USING (true)").format(
                sql.Identifier(painel["user"])))
        cur.execute(sql.SQL(FUNCAO_FILA.format(
            esquema=sql.Identifier(esquema).as_string(con))))
        cur.execute(sql.SQL(
            "ALTER FUNCTION pegar_trabalho(interval) OWNER TO {f};"
            " GRANT USAGE ON SCHEMA {e} TO {a}, {p}, {f};"
            " GRANT SELECT, UPDATE ON trabalhos TO {f};"
            " GRANT SELECT, INSERT, UPDATE ON {tabs} TO {a};"
            " GRANT USAGE ON ALL SEQUENCES IN SCHEMA {e} TO {a};"
            " GRANT SELECT ON consumo TO {p};"
            " REVOKE ALL ON FUNCTION pegar_trabalho(interval)"
            " FROM PUBLIC;"
            " GRANT EXECUTE ON FUNCTION pegar_trabalho(interval)"
            " TO {a}").format(
                e=e, a=sql.Identifier(app["user"]),
                p=sql.Identifier(painel["user"]),
                f=sql.Identifier(FILA),
                tabs=sql.SQL(", ").join(
                    map(sql.Identifier, TABELAS))))
        cur.execute("SELECT pg_advisory_unlock(26)")


class Banco:
    """Conexões do serviço. Toda consulta de empresa passa por
    `da_empresa`; o painel tem a conexão dele."""

    def __init__(self, url_app: str, url_painel: str,
                 esquema: str = "plataforma",
                 tamanho: int = 4) -> None:
        self.esquema = esquema
        opcao = f"-c search_path={esquema}"
        self.url_app = make_conninfo(url_app, options=opcao)
        self.url_painel = make_conninfo(url_painel, options=opcao)
        self.livres: queue.LifoQueue = queue.LifoQueue(tamanho)

    def _pegar(self) -> psycopg.Connection:
        try:
            con = self.livres.get_nowait()
            if not con.closed:
                return con
        except queue.Empty:
            pass
        return psycopg.connect(self.url_app, row_factory=dict_row)

    def _devolver(self, con: psycopg.Connection) -> None:
        if con.closed or con.info.transaction_status:
            con.close()           # algo ficou aberto: descarta
            return
        try:
            self.livres.put_nowait(con)
        except queue.Full:
            con.close()

    @contextmanager
    def da_empresa(self, empresa: str
                   ) -> Iterator[psycopg.Connection]:
        """Uma transação marcada com a empresa."""
        con = self._pegar()
        try:
            with con.transaction():
                con.execute("SELECT set_config('app.empresa',"
                            " %s, true)", (empresa,))
                yield con
        finally:
            self._devolver(con)

    @contextmanager
    def sem_empresa(self) -> Iterator[psycopg.Connection]:
        """Uma transação sem marca (a da fila, e a dos testes)."""
        con = self._pegar()
        try:
            with con.transaction():
                yield con
        finally:
            self._devolver(con)

    @contextmanager
    def painel(self) -> Iterator[psycopg.Connection]:
        with psycopg.connect(self.url_painel,
                             row_factory=dict_row) as con:
            yield con

    def fechar(self) -> None:
        while not self.livres.empty():
            self.livres.get_nowait().close()


def urls_locais(url_dono: str) -> tuple[str, str]:
    """URLs do app e do painel no mesmo servidor do dono, para
    testes e para rodar fora do container. A senha sai do dono:
    a mesma em toda execução, para uma migração não trocar a
    senha de quem já está conectado."""
    def senha(papel: str) -> str:
        return hashlib.sha256(f"{url_dono}|{papel}".encode()
                              ).hexdigest()[:24]
    return tuple(make_conninfo(url_dono, user=u, password=senha(u))
                 for u in (APP, PAINEL))


@contextmanager
def banco_temporario(url_dono: str | None = None
                     ) -> Iterator[Banco]:
    """Esquema próprio, migrado e apagado no fim."""
    url_dono = url_dono or os.environ.get("DATABASE_URL")
    if not url_dono:
        raise SystemExit("defina DATABASE_URL (veja o .env)")
    esquema = f"p6_{os.getpid()}_{secrets.token_hex(3)}"
    app, painel = urls_locais(url_dono)
    migrar(url_dono, app, painel, esquema)
    banco = Banco(app, painel, esquema)
    try:
        yield banco
    finally:
        banco.fechar()
        with psycopg.connect(url_dono, autocommit=True) as con:
            con.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(
                sql.Identifier(esquema)))
