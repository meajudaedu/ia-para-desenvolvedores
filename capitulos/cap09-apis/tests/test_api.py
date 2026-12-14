"""A API intermediária com o provedor simulado: sem rede e sem chave de provedor."""
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from aurora_ia import (ErroPermanente, ErroTransitorio, Preco, ProvedorSimulado,
                       RegistroDeConsumo)
from cap09.app import criar_app
from cap09.chaves import Chaves, resumo
from cap09.config import Config

PRECO = Preco(Decimal("1.00"), Decimal("4.00"))   # fictício, por milhão de tokens
PERGUNTA = {"texto": "Quanto custa o galão de detergente neutro?"}


@pytest.fixture
def montar(tmp_path):
    def _montar(provedor=None, **config):
        chaves = Chaves(tmp_path / "chaves.txt")
        chave = chaves.nova("aurora", "lucas")
        registro = RegistroDeConsumo()
        app = criar_app(provedor or ProvedorSimulado(), chaves, registro,
                        Config(preco=PRECO, **config))
        cli = TestClient(app)
        cli.headers["Authorization"] = f"Bearer {chave}"
        return cli, registro, chave
    return _montar


def eventos(texto: str) -> list[tuple[str, str]]:
    """Lê o corpo SSE em pares (evento, dados), ignorando comentários."""
    pares = []
    for bloco in texto.strip().split("\n\n"):
        campos = dict(linha.split(": ", 1) for linha in bloco.splitlines() if not linha.startswith(":"))
        pares.append((campos.get("event", "message"), campos.get("data", "")))
    return pares


def test_sem_chave_ou_com_chave_errada_recebe_401(montar):
    cli, _, _ = montar()
    assert cli.post("/v1/respostas", json=PERGUNTA, headers={"Authorization": ""}).status_code == 401
    errada = cli.post("/v1/respostas", json=PERGUNTA, headers={"Authorization": "Bearer aur_x"})
    assert errada.status_code == 401


def test_arquivo_de_chaves_guarda_so_o_hash(montar, tmp_path):
    _, _, chave = montar()
    conteudo = (tmp_path / "chaves.txt").read_text()
    assert chave not in conteudo and resumo(chave) in conteudo


def test_resposta_completa_grava_consumo_da_empresa(montar):
    cli, registro, _ = montar(ProvedorSimulado(["O galão sai por R$ 38,90."]))
    r = cli.post("/v1/respostas", json=PERGUNTA)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["texto"] == "O galão sai por R$ 38,90." and corpo["completa"] is True
    assert Decimal(corpo["custo_usd"]) > 0
    assert registro.total_por_empresa()["aurora"] == Decimal(corpo["custo_usd"])


def test_texto_grande_demais_e_recusado_antes_do_modelo(montar):
    provedor = ProvedorSimulado()
    cli, _, _ = montar(provedor)
    assert cli.post("/v1/respostas", json={"texto": "x" * 4001}).status_code == 422
    assert provedor.chamadas == []


def test_erro_transitorio_e_repetido(montar):
    provedor = ProvedorSimulado(["ok"], falhas=[ErroTransitorio("429", status=429)])
    cli, _, _ = montar(provedor)
    assert cli.post("/v1/respostas", json=PERGUNTA).json()["texto"] == "ok"
    assert len(provedor.chamadas) == 2


def test_erro_permanente_vira_502_sem_detalhe_do_provedor(montar):
    detalhe = "invalid x-api-key sk-ant-SEGREDO"
    cli, _, _ = montar(ProvedorSimulado(falhas=[ErroPermanente(detalhe, status=401)]))
    r = cli.post("/v1/respostas", json=PERGUNTA)
    assert r.status_code == 502 and "SEGREDO" not in r.text


def test_provedor_fora_do_ar_vira_503_depois_das_tentativas(montar):
    falhas = [ErroTransitorio("529", status=529)] * 3
    provedor = ProvedorSimulado(falhas=falhas)
    cli, _, _ = montar(provedor, tentativas=3)
    assert cli.post("/v1/respostas", json=PERGUNTA).status_code == 503
    assert len(provedor.chamadas) == 3


def test_orcamento_esgotado_recusa_com_429(montar):
    cli, _, _ = montar(ProvedorSimulado(["x" * 400] * 2), orcamento_diario=Decimal("0.0001"))
    assert cli.post("/v1/respostas", json=PERGUNTA).status_code == 200
    r = cli.post("/v1/respostas", json=PERGUNTA)
    assert r.status_code == 429 and "orçamento" in r.json()["detail"]


def test_fluxo_entrega_trechos_e_evento_final(montar):
    cli, registro, _ = montar(ProvedorSimulado(["O galão sai por R$ 38,90."]))
    r = cli.post("/v1/respostas/fluxo", json=PERGUNTA)
    assert r.headers["content-type"].startswith("text/event-stream")
    pares = eventos(r.text)
    trechos = [d for e, d in pares if e == "trecho"]
    assert trechos[0] == '"O "' and len(trechos) == 6
    assert pares[-1][0] == "fim" and '"completa": true' in pares[-1][1].replace(":true", ": true")
    assert "aurora" in registro.total_por_empresa()


def test_fluxo_interrompido_avisa_o_cliente_e_registra_estimativa(montar):
    provedor = ProvedorSimulado(["um dois três quatro cinco"], interromper_apos=3)
    cli, registro, _ = montar(provedor)
    pares = eventos(cli.post("/v1/respostas/fluxo", json=PERGUNTA).text)
    assert [e for e, _ in pares] == ["trecho", "trecho", "trecho", "erro"]
    assert len(provedor.chamadas) == 1          # não repetiu depois de entregar texto
    assert registro.total_por_empresa()["aurora"] > 0


def test_fluxo_repete_se_cair_antes_do_primeiro_trecho(montar):
    provedor = ProvedorSimulado(["ok"], falhas=[ErroTransitorio("timeout")])
    cli, _, _ = montar(provedor)
    pares = eventos(cli.post("/v1/respostas/fluxo", json=PERGUNTA).text)
    assert pares[0] == ("trecho", '"ok"') and pares[-1][0] == "fim"


def test_fluxo_com_provedor_fora_do_ar_recebe_status_de_erro(montar):
    cli, _, _ = montar(ProvedorSimulado(falhas=[ErroTransitorio("529")] * 3))
    assert cli.post("/v1/respostas/fluxo", json=PERGUNTA).status_code == 503


def test_cors_libera_so_a_origem_configurada(montar):
    cli, _, _ = montar(origens=("https://portal.aurora.example",))
    ok = cli.options("/v1/respostas", headers={"Origin": "https://portal.aurora.example",
                                               "Access-Control-Request-Method": "POST"})
    outra = cli.options("/v1/respostas", headers={"Origin": "https://outro.example",
                                                  "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "https://portal.aurora.example"
    assert "access-control-allow-origin" not in outra.headers


def test_consumo_mostra_so_a_empresa_da_chave(montar):
    cli, _, _ = montar(ProvedorSimulado(["resposta"]))
    cli.post("/v1/respostas", json=PERGUNTA)
    corpo = cli.get("/v1/consumo").json()
    assert corpo["empresa"] == "aurora" and Decimal(corpo["gasto_hoje_usd"]) > 0
