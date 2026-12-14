import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ferramentas"))
from verificar_branch import verificar  # noqa: E402


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Repositório Git temporário com uma main e uma branch de trabalho do 'agente'."""
    monkeypatch.chdir(tmp_path)
    run = lambda *a: subprocess.run(["git", *a], check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("config", "user.email", "teste@aurora.example")
    run("config", "user.name", "Teste")
    Path("src/aurora_precos").mkdir(parents=True)
    Path("src/aurora_precos/tabela_oficial.py").write_text("PRECOS = {}\n")
    Path("src/aurora_precos/desconto.py").write_text("# vazio\n")
    run("add", "-A")
    run("commit", "-q", "-m", "base")
    run("checkout", "-q", "-b", "agente/desconto")
    return run


def commit(run, arquivo: str, conteudo: str):
    Path(arquivo).write_text(conteudo)
    run("add", "-A")
    run("commit", "-q", "-m", "mudança do agente")


def test_mudanca_limpa_passa(repo):
    commit(repo, "src/aurora_precos/desconto.py", "def desconto():\n    return 0\n")
    assert verificar("main", rodar_testes=False) == []


def test_arquivo_protegido_reprova(repo):
    commit(repo, "src/aurora_precos/tabela_oficial.py", "PRECOS = {'X': 1}\n")
    assert any("protegido" in p for p in verificar("main", rodar_testes=False))


def test_segredo_no_diff_reprova(repo):
    commit(repo, "src/aurora_precos/desconto.py", 'API_KEY = "sk-abcdefghijklmnopqrstuvwx"\n')
    assert any("segredo" in p for p in verificar("main", rodar_testes=False))


def test_trabalhar_na_main_reprova(repo):
    repo("checkout", "-q", "main")
    assert any("branch" in p for p in verificar("main", rodar_testes=False))
