"""Testes do laboratório 21. Nada sai da máquina."""
import ast
from pathlib import Path

import pytest
import yaml
from aurora_ia import (ErroPermanente, ErroTransitorio, Mensagem,
                       ProvedorSimulado, banco_aurora)
from cap10.gravacoes import provedor_gravado
from cap10.extrator import PROMPT, processar
from cap13.embeddings import criar_embedder

from cap21.cache import CacheExato, CacheSemantico
from cap21.empresas import (DADOS, Auditoria, Contexto, Empresa,
                            ConfiguracaoInvalida, carregar)
from cap21.fio import provedor_falso
from cap21.gravadas import emails, remetentes, textos
from cap21.roteador import Disjuntor, Rota, Roteador
from cap21.servico import montar

MSG = [Mensagem("system", "s"), Mensagem("user", "oi")]


class Relogio:
    def __init__(self) -> None:
        self.agora = 0.0

    def __call__(self) -> float:
        return self.agora


# --- 1. O mesmo domínio com qualquer provedor -------------------

@pytest.mark.parametrize("formato",
                         ["openai", "anthropic", "ollama"])
def test_destinos_iguais_em_todos_os_provedores(formato):
    ref = provedor_gravado(PROMPT)
    p, servidor = provedor_falso(formato, textos())
    for bruto in emails().values():
        rem = remetentes()
        a = processar(bruto, ref, "m", banco_aurora(), rem)
        b = processar(bruto, p, "m", banco_aurora(), rem)
        assert (a.destino, a.motivos) == (b.destino, b.motivos)
    assert len(servidor.recebidos) == 7


def test_dominio_nao_importa_sdk():
    pasta = (Path(__file__).resolve().parents[2]
             / "cap10-respostas-estruturadas" / "src" / "cap10")
    proibidos = {"openai", "anthropic", "httpx", "httpx2"}
    for arq in pasta.glob("*.py"):
        arvore = ast.parse(arq.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            nomes = ([a.name for a in no.names]
                     if isinstance(no, ast.Import) else
                     [no.module or ""]
                     if isinstance(no, ast.ImportFrom) else [])
            for n in nomes:
                assert n.split(".")[0] not in proibidos, arq.name


# --- 2. Roteador e disjuntor ------------------------------------

def rota(nome, falhas=(), modelos=None):
    fila = list(falhas)

    def responder(_):
        if fila:
            raise fila.pop(0)
        return "ok de " + nome
    return Rota(nome, ProvedorSimulado(responder),
                modelos or {"x": nome + "-m"},
                Disjuntor(limite=2, pausa=10, relogio=relogio))


relogio = Relogio()


def test_reserva_assume_e_disjuntor_abre():
    relogio.agora = 0
    t = [ErroTransitorio("x", status=503)] * 5
    a, b = rota("a", t), rota("b")
    r = Roteador([a, b])
    assert r.gerar(MSG, modelo="x").texto == "ok de b"
    assert r.gerar(MSG, modelo="x").texto == "ok de b"
    assert a.disjuntor.estado == "aberto"
    r.gerar(MSG, modelo="x")
    assert "a: pulada (disjuntor aberto)" in r.eventos
    assert len(a.provedor.chamadas) == 2
    relogio.agora = 11
    assert a.disjuntor.estado == "meio aberto"


def test_modelo_fisico_vem_da_rota():
    a = rota("a", modelos={"x": "fisico-a"})
    r = Roteador([a]).gerar(MSG, modelo="x")
    assert r.modelo == "fisico-a"


def test_erro_do_pedido_nao_troca_de_rota():
    a = rota("a", [ErroPermanente("ruim", status=400)])
    b = rota("b")
    with pytest.raises(ErroPermanente):
        Roteador([a, b]).gerar(MSG, modelo="x")
    assert b.provedor.chamadas == []


def test_chave_recusada_troca_de_rota():
    a = rota("a", [ErroPermanente("chave", status=401)])
    assert Roteador([a, rota("b")]).gerar(
        MSG, modelo="x").texto == "ok de b"


def test_todas_falham_e_rota_sem_modelo_e_ignorada():
    relogio.agora = 0
    a = rota("a", [ErroTransitorio("x", status=503)])
    b = rota("b", modelos={"y": "b-y"})
    with pytest.raises(ErroTransitorio, match="a: 503"):
        Roteador([a, b]).gerar(MSG, modelo="x")
    assert b.provedor.chamadas == []


# --- 3. Cache exato ---------------------------------------------

def test_cache_exato_por_escopo_e_ttl():
    rel = Relogio()
    p = ProvedorSimulado(lambda m: "r")
    c1 = CacheExato(p, "aurora", ttl=60, relogio=rel)
    c2 = CacheExato(p, "boreal", ttl=60, relogio=rel)
    c1.gerar(MSG, modelo="m")
    assert c1.gerar(MSG, modelo="m").tokens_entrada == 0
    c2.gerar(MSG, modelo="m")         # outra empresa: não vê
    rel.agora = 61
    c1.gerar(MSG, modelo="m")         # venceu
    assert len(p.chamadas) == 3
    assert (c1.placar.acertos, c1.placar.faltas) == (1, 2)


def test_cache_nao_guarda_resposta_cortada():
    from aurora_ia import Resposta
    p = ProvedorSimulado(lambda m: Resposta(
        "meio", "m", 1, 1, motivo_parada="limite"))
    c = CacheExato(p, "aurora")
    c.gerar(MSG, modelo="m")
    c.gerar(MSG, modelo="m")
    assert len(p.chamadas) == 2


def test_cache_muda_com_opcoes():
    p = ProvedorSimulado(lambda m: "r")
    c = CacheExato(p, "aurora")
    c.gerar(MSG, modelo="m", temperatura=0)
    c.gerar(MSG, modelo="m", temperatura=1)
    assert len(p.chamadas) == 2


# --- 4. Cache semântico -----------------------------------------

def test_cache_semantico_erra_com_limiar_baixo(monkeypatch):
    monkeypatch.setenv("AURORA_EMBEDDINGS", "simulado")
    p = ProvedorSimulado(lambda m: m[-1].conteudo)
    c = CacheSemantico(p, "aurora", criar_embedder(), 0.8)

    def perguntar(t):
        return c.gerar([Mensagem("user", t)], modelo="m").texto
    perguntar("Qual o prazo de entrega para Goiânia?")
    falso = perguntar("Qual o prazo de entrega para Anápolis?")
    assert "Goiânia" in falso            # acerto falso
    c2 = CacheSemantico(p, "aurora", criar_embedder(), 0.95)
    c2.gerar([Mensagem("user", "Prazo para Goiânia?")],
             modelo="m")
    assert "Anápolis" in c2.gerar(
        [Mensagem("user", "Prazo para Anápolis?")],
        modelo="m").texto


# --- 5. Multiempresa --------------------------------------------

def test_empresa_que_nao_pode_mandar_dados_para_nuvem():
    with pytest.raises(ConfiguracaoInvalida):
        Empresa("x", "X", False, 0, [
            {"nome": "openai", "formato": "openai",
             "modelos": {}}]).conferir()
    assert carregar()["boreal"].rotas[0]["nome"] == "ollama-local"


def test_auditoria_isolada_e_sem_conteudo():
    aud = Auditoria()
    a, b = Contexto("aurora", "ana"), Contexto("boreal", "bia")
    aud.registrar(a, "op", "openai", "m", 10, 2,
                  "CPF 123.456.789-00", "pronto")
    aud.registrar(b, "op", "ollama", "m", 10, 2, "x", "pronto")
    linhas = aud.consultar(a)
    assert len(linhas) == 1 and linhas[0][0] == "ana"
    assert "123" not in str(linhas)


def test_servico_espera_sem_cair_para_a_nuvem():
    def fabrica(r):
        return provedor_falso(r["formato"], textos(),
                              [503] * 9)[0]
    boreal = yaml.safe_load(
        (DADOS / "remetentes-boreal.yaml").read_text())
    svc = montar(carregar(), fabrica,
                 {"aurora": banco_aurora(),
                  "boreal": banco_aurora()},
                 {"aurora": remetentes(), "boreal": boreal})
    bruto = (DADOS / "emails" / "boreal-reposicao.eml"
             ).read_text(encoding="utf-8")
    res = svc.processar(Contexto("boreal", "atendimento"), bruto)
    assert res.destino == "aguardando"
    eventos = svc.instalacoes["boreal"].pilha.roteador.eventos
    assert all("ollama-local" in e for e in eventos)
