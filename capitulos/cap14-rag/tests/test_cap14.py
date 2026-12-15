import os

import pytest
from aurora_ia import ProvedorSimulado
from cap07.biblioteca import carregar as carregar_prompt
from cap13.embeddings import EmbedderSimulado
from cap14.assistente import NAO_ENCONTREI, Assistente, citacoes
from cap14.base import BaseMemoria, BasePostgres
from cap14.gravacoes import provedor_gravado
from cap14.ingestao import (Documento, carregar, fatiar, ler_html,
                            ler_markdown, por_tamanho)
from cap14.recuperacao import Recuperador

PROMPT = carregar_prompt("responder-com-fontes", 1)


def test_markdown_traz_metadados_e_secoes():
    doc = ler_markdown("x.md", "---\ntitulo: X\npublico: todos\n"
                       "atualizado: 2026-01-02\n---\n# X\n\n"
                       "## Um\nTexto  um.\n\n## Dois\nTexto dois.\n")
    assert (doc.publico, doc.atualizado) == ("todos", "2026-01-02")
    assert doc.secoes == (("Um", "Texto um."), ("Dois", "Texto dois."))


def test_html_ignora_menu_e_rodape():
    doc = ler_html("b.html", '<meta name="publico" content="todos">'
                   "<nav>Início Sair</nav><h1>B</h1><h2>Vale</h2>"
                   "<p>R$ 42 por <b>dia</b></p><footer>uso interno"
                   "</footer>")
    assert doc.secoes == (("Vale", "R$ 42 por dia"),)


def test_html_sem_publico_fica_restrito_a_gestores():
    doc = ler_html("b.html", "<h1>B</h1><h2>S</h2><p>t</p>")
    assert doc.publico == "gestores"


def test_fatiamento_por_tamanho_registra_as_secoes_cobertas():
    doc = Documento("a.md", "A", "todos", "2026-01-01",
                    (("S1", "a " * 50), ("S2", "b " * 50)))
    pedacos = list(por_tamanho(doc, palavras=60, sobra=15))
    assert pedacos[0].secoes == ("S1", "S2")
    assert len(pedacos) == 2


def test_manual_tem_documentos_dos_dois_publicos():
    publicos = {d.publico for d in carregar()}
    assert publicos == {"todos", "gestores"}


def criar(respostas=(), limiar=0.0):
    emb = EmbedderSimulado()
    base = BaseMemoria()
    base.atualizar(fatiar(carregar()), emb)
    provedor = ProvedorSimulado(respostas)
    rec = Recuperador(base, emb)
    return Assistente(rec, provedor, PROMPT, "simulado-1",
                      limiar), provedor


def test_colaborador_nunca_recebe_trecho_de_gestor():
    assistente, _ = criar()
    for pergunta in ["reajuste por mérito", "desligamento",
                     "guia do gestor horas extras"]:
        achados = assistente.recuperador.buscar(
            pergunta, "colaborador", 10)
        assert all(a.pedaco.publico == "todos" for a in achados)


def test_gestor_recebe_o_guia_do_gestor():
    assistente, _ = criar()
    achados = assistente.recuperador.buscar(
        "reajuste por mérito", "gestor", 4)
    assert achados[0].pedaco.arquivo == "gestores.md"


def test_abaixo_do_limiar_nem_chama_o_modelo():
    assistente, provedor = criar(limiar=2.0)
    r = assistente.perguntar("férias", "colaborador")
    assert r.situacao == "abaixo_do_limiar"
    assert provedor.chamadas == []


def test_modelo_sem_base_vira_nao_encontrei():
    assistente, _ = criar(["NAO_ENCONTREI"])
    r = assistente.perguntar("férias meio período", "colaborador")
    assert (r.texto, r.situacao) == (NAO_ENCONTREI,
                                     "modelo_sem_base")


@pytest.mark.parametrize("texto", ["Pode sim.", "Pode [9]."])
def test_resposta_sem_citacao_valida_e_bloqueada(texto):
    assistente, _ = criar([texto])
    r = assistente.perguntar("dividir férias", "colaborador")
    assert r.situacao == "sem_citacao_valida"


def test_resposta_com_citacao_traz_a_fonte_e_a_revisao():
    assistente, provedor = criar(["Até três períodos [1]."])
    r = assistente.perguntar("dividir as férias em períodos",
                             "colaborador")
    assert r.situacao == "respondida"
    assert "revisado em" in r.fontes[0]
    contexto = provedor.chamadas[0][0].conteudo
    assert '<fonte n="1"' in contexto


def test_citacoes_le_todos_os_numeros():
    assert citacoes("a [1] b [3] c [1]") == {1, 3}


def test_gravacao_escolhe_pelo_contexto():
    provedor = provedor_gravado(PROMPT)
    from aurora_ia import Mensagem
    p = "A empresa ajuda a pagar a internet de quem trabalha remoto?"
    r = provedor.gerar([Mensagem("system", "... R$ 150,00 ..."),
                        Mensagem("user", p)])
    assert "R$ 150,00" in r.texto


@pytest.mark.skipif(not os.environ.get("DATABASE_URL"),
                    reason="precisa do PostgreSQL (make up)")
def test_postgres_filtra_publico_e_atualiza_so_o_que_mudou():
    # Esquema separado, para o teste não apagar a base de verdade.
    import psycopg
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url, autocommit=True) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS cap14_teste")
    emb = EmbedderSimulado()
    base = BasePostgres(url + "?options=-csearch_path%3D"
                        "cap14_teste,public")
    base.recriar(emb.dimensoes)
    pedacos = fatiar(carregar())
    assert base.atualizar(pedacos, emb).novos == len(pedacos)
    assert base.atualizar(pedacos, emb).iguais == len(pedacos)
    vetor = emb.vetorizar(["reajuste por mérito"], "consulta")[0]
    achados = base.por_vetor(vetor, ["todos"], 50)
    assert achados and all(c.pedaco.publico == "todos"
                           for c in achados)
    palavras = base.por_palavras("reajuste mérito", ["todos"], 50)
    assert all(c.pedaco.arquivo != "gestores.md" for c in palavras)
