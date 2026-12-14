import httpx
import pytest

from cap05.memoria import memoria_pesos_gb, memoria_total_gb
from cap05.ollama import Ollama
from cap05.resumir_vendas import tabela_de_vendas


def falso_ollama(rotas: dict) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=rotas[req.url.path])))


def test_memoria_de_um_modelo_de_8_bilhoes():
    assert memoria_pesos_gb(8, 16) == pytest.approx(14.9, abs=0.1)   # sem quantização
    assert memoria_pesos_gb(8, 4) == pytest.approx(3.7, abs=0.1)     # quantizado em 4 bits
    assert memoria_total_gb(8, 4) == pytest.approx(4.5, abs=0.1)


def test_tokens_por_segundo_sai_das_duracoes_em_nanossegundos():
    resposta = {"model": "local", "message": {"role": "assistant", "content": "ok"},
                "prompt_eval_count": 120, "eval_count": 50, "total_duration": 3_000_000_000,
                "load_duration": 1_000_000_000, "eval_duration": 2_000_000_000}
    m = Ollama("http://teste", falso_ollama({"/api/chat": resposta})).conversar("local", [])
    assert m.tokens_por_segundo == 25.0 and m.segundos_carga == 1.0 and m.tokens_saida == 50


def test_modelos_carregados_mostra_quanto_esta_na_gpu():
    ps = {"models": [{"name": "local", "model": "local", "size": 6 * 1024**3, "size_vram": 3 * 1024**3}]}
    carregados = Ollama("http://teste", falso_ollama({"/api/ps": ps})).modelos_carregados()
    assert carregados == [{"nome": "local", "memoria_gb": 6.0, "na_gpu": 0.5}]


def test_tabela_de_vendas_sai_do_banco_da_aurora():
    tabela = tabela_de_vendas()
    assert tabela.startswith("cliente | situação | total")
    assert "Hospital Santa Clara" in tabela
