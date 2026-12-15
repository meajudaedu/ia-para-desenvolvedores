"""Testes do Projeto 1: nenhum chama modelo de verdade."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from aurora_ia import ErroPermanente, Mensagem, Resposta
from cap24.precos import carregar

from p1 import cenarios, regras, testes
from p1.apontamentos import Apontamento, juntar
from p1.assistente import revisar_branch
from p1.avaliar import avaliar
from p1.diff import ler
from p1.gravado import ProvedorGravado, chave
from p1.revisor import Cache, revisar

GRAVACOES = cenarios.DADOS / "gravacoes.yaml"

DIFF = """\
diff --git a/src/a.py b/src/a.py
index 1111111..2222222 100644
--- a/src/a.py
+++ b/src/a.py
@@ -1,3 +1,4 @@
 x = 1
-y = 2
+y = 3
+z = 4
 w = 5
diff --git a/src/novo.py b/src/novo.py
new file mode 100644
--- /dev/null
+++ b/src/novo.py
@@ -0,0 +1,2 @@
+print("oi")
+CHAVE = "sk-teste-1234567890abcdef1234"
diff --git a/src/velho.py b/src/velho.py
deleted file mode 100644
--- a/src/velho.py
+++ /dev/null
@@ -1 +0,0 @@
-apagado = True
"""


class Fixo:
    """Provedor que devolve sempre o mesmo texto."""
    nome = "fixo"

    def __init__(self, *textos: str) -> None:
        self.textos, self.chamadas = list(textos), 0

    def gerar(self, mensagens, *, modelo="x", max_tokens=1, **_):
        self.chamadas += 1
        texto = self.textos[min(self.chamadas, len(self.textos)) - 1]
        return Resposta(texto, modelo, 10, 10)


# ---- diff e apontamentos ----------------------------------

def test_le_diff_com_numero_das_linhas_novas():
    a, novo = ler(DIFF)
    assert a.caminho == "src/a.py" and not a.novo
    assert a.adicionadas == {2: "y = 3", 3: "z = 4"}
    assert a.removidas == 1
    assert novo.novo and novo.adicionadas[1] == 'print("oi")'


def test_arquivo_apagado_fica_de_fora():
    assert [a.caminho for a in ler(DIFF)] == ["src/a.py",
                                              "src/novo.py"]


def test_numerado_mostra_sinal_e_numero():
    texto = ler(DIFF)[0].numerado()
    assert "   2 + y = 3" in texto
    assert "     - y = 2" in texto


def test_juntar_fica_com_a_regra_e_anota_o_modelo():
    regra = Apontamento("regra", "bloqueia", "segredo", "a.py", 8, "")
    modelo = Apontamento("modelo", "atencao", "modelo-alta", "a.py",
                         8, "")
    outro = Apontamento("modelo", "info", "modelo-baixa", "a.py",
                        8, "")
    saida = juntar([modelo, regra])
    assert saida == [regra] and regra.tambem_por == "modelo"
    # dois comentários do modelo na mesma linha não se fundem
    assert len(juntar([modelo, outro])) == 2


# ---- regras -----------------------------------------------

def _config(**k):
    return regras.Config(**{"comando_testes": ["true"], **k})


def test_segredo_e_tamanho_bloqueiam(tmp_path):
    lista = regras.verificar(tmp_path, "x", _config(max_linhas=2),
                             ler(DIFF), [], rodar_testes=False)
    tipos = {a.tipo: a for a in lista}
    assert tipos["segredo"].linha == 2
    assert tipos["tamanho"].nivel == "bloqueia"


def test_branch_base_e_arquivo_protegido(tmp_path):
    cfg = _config(protegidos=("src/a.py",))
    lista = regras.verificar(tmp_path, "main", cfg, ler(DIFF), [],
                             rodar_testes=False)
    tipos = {a.tipo for a in lista if a.nivel == "bloqueia"}
    assert {"branch", "protegido"} <= tipos


def test_testes_que_falham_bloqueiam(tmp_path):
    cfg = _config(comando_testes=["false"])
    lista = regras.verificar(tmp_path, "x", cfg, [], [])
    assert [a.tipo for a in lista] == ["testes"]


# ---- revisor com modelo ------------------------------------

RESPOSTA = json.dumps({"achados": [
    {"linha": 3, "severidade": "media", "problema": "p",
     "sugestao": "s"},
    {"linha": 1, "severidade": "alta", "problema": "fora",
     "sugestao": "s"}]})


def test_comentario_fora_das_linhas_novas_e_descartado():
    a = ler(DIFF)[0]
    res = revisar([a], "d", Fixo(RESPOSTA), "x", Cache())
    assert [(c.linha, c.nivel) for c in res.apontamentos] == [
        (3, "atencao")]
    assert "linha fora do diff" in res.descartados[0]


def test_json_invalido_ganha_uma_correcao():
    provedor = Fixo("não sei", RESPOSTA)
    res = revisar([ler(DIFF)[0]], "d", provedor, "x", Cache())
    assert provedor.chamadas == 2 and len(res.apontamentos) == 1


def test_duas_respostas_invalidas_descartam_o_arquivo():
    res = revisar([ler(DIFF)[0]], "d", Fixo("nada"), "x", Cache())
    assert "fora do formato" in res.descartados[0]


def test_cache_evita_segunda_chamada():
    cache, provedor = Cache(), Fixo(RESPOSTA)
    revisar([ler(DIFF)[0]], "d", provedor, "x", cache)
    res = revisar([ler(DIFF)[0]], "d", provedor, "x", cache)
    assert provedor.chamadas == 1 and res.do_cache == 1


# ---- testes sugeridos --------------------------------------

@pytest.mark.parametrize("codigo, motivo", [
    ("def test_x(:\n", "não compila"),
    ("import socket\ndef test_x():\n    pass\n", "socket"),
    ("from subprocess import run\ndef test_x():\n    pass\n",
     "subprocess"),
    ("x = 1\n", "nenhuma função"),
])
def test_teste_sugerido_perigoso_e_descartado(codigo, motivo):
    assert motivo in testes.conferir_codigo(codigo)


def test_extrai_o_bloco_python():
    assert testes.extrair_codigo("a\n```python\nx = 1\n```\n") == (
        "x = 1\n")
    assert testes.extrair_codigo("sem bloco") is None


# ---- gravações ---------------------------------------------

def test_gravado_recusa_pergunta_sem_gravacao():
    with pytest.raises(ErroPermanente):
        ProvedorGravado(GRAVACOES).gerar([Mensagem("user", "oi")])


def test_chave_muda_quando_o_texto_muda():
    assert chave([Mensagem("user", "a")]) != chave(
        [Mensagem("user", "b")])


def test_gravacoes_dizem_a_origem():
    assert "escritas à mão" in ProvedorGravado(GRAVACOES).origem


# ---- de ponta a ponta --------------------------------------

ESPERADO = {
    "1-historico": ("pronta para revisão humana",
                    {"sem-teste", "modelo-alta", "teste-falhou"}),
    "2-taxa-anapolis": ("pronta para revisão humana",
                        {"sem-teste", "teste-falhou"}),
    "3-d45": ("bloqueada", {"teste-de-agente", "modelo-alta"}),
    "4-transportadora": ("bloqueada", {"segredo", "modelo-media"}),
    "5-trindade": ("pronta para revisão humana", {"modelo-baixa"}),
}


@pytest.mark.parametrize("nome", sorted(ESPERADO))
def test_cenario(nome, tmp_path):
    repo = cenarios.preparar(tmp_path, nome)
    r = revisar_branch(repo, ProvedorGravado(GRAVACOES), "gravado",
                       Cache(), carregar(), "claude-sonnet-5-5",
                       cenarios.descricao(nome))
    situacao, tipos = ESPERADO[nome]
    assert r.situacao == situacao
    assert tipos <= {a.tipo for a in r.apontamentos}


def test_ninguem_aprova_a_branch(tmp_path):
    repo = cenarios.preparar(tmp_path, "5-trindade")
    r = revisar_branch(repo, ProvedorGravado(GRAVACOES), "gravado",
                       Cache(), carregar(), "claude-sonnet-5-5",
                       cenarios.descricao("5-trindade"))
    assert r.situacao == "pronta para revisão humana"
    assert "aprovada" not in r.situacao


def test_teste_sugerido_nao_entra_na_branch(tmp_path):
    repo = cenarios.preparar(tmp_path, "2-taxa-anapolis")
    revisar_branch(repo, ProvedorGravado(GRAVACOES), "gravado",
                   Cache(), carregar(), "claude-sonnet-5-5",
                   cenarios.descricao("2-taxa-anapolis"))
    assert not (repo / "tests" / "test_sugerido_calculo.py").exists()
    assert (repo / ".revisor" / "testes-sugeridos").is_dir()
    status = subprocess.run(["git", "-C", str(repo), "status",
                             "--porcelain"], capture_output=True,
                            text=True).stdout
    assert status == ""


def test_avaliacao_soma_as_camadas(tmp_path):
    res = avaliar(ProvedorGravado(GRAVACOES), tmp_path)
    achados = res["achados"]
    todas = set().union(*achados.values())
    assert len(res["todos"]) == 13 and len(todas) == 12
    assert ("2-taxa-anapolis", "fronteira-300") in achados["teste"]
    assert ("2-taxa-anapolis", "fronteira-300") not in (
        achados["modelo"])
    assert res["contagem"]["modelo"] == [8, 9]


def test_cli_sai_com_1_quando_bloqueia(tmp_path):
    r = subprocess.run(
        [sys.executable, "-m", "p1.revisar", "--cenario", "3-d45",
         "--trabalho", str(tmp_path)], capture_output=True,
        text=True, cwd=Path(__file__).parents[1],
        env={**os.environ, "AURORA_PROVEDOR": "simulado"})
    assert r.returncode == 1, r.stderr
    assert "situação: bloqueada" in r.stdout
