"""Testes do laboratório 25.

Os de configuração e de arquivos rodam sem nada. Os marcados com
`docker` constroem a imagem e sobem os containers de verdade, num
projeto separado (aurora-teste) e na porta 18024.
"""
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

from cap25.config import ConfiguracaoInvalida, segredo, url_do_banco

LAB = Path(__file__).resolve().parents[1]
COMPOSE = yaml.safe_load((LAB / "compose.yaml").read_text())
DOCKERFILE = (LAB / "Dockerfile").read_text()


# --- 1. Segredos só por arquivo ----------------------------------

def test_segredo_vem_do_arquivo(tmp_path):
    arq = tmp_path / "chave.txt"
    arq.write_text("abc123\n")
    assert segredo("CHAVE", {"CHAVE_FILE": str(arq)}) == "abc123"


@pytest.mark.parametrize("amb, erro", [
    ({"CHAVE": "abc123"}, "variável de ambiente"),
    ({}, "defina CHAVE_FILE")])
def test_segredo_recusa_variavel_e_falta(amb, erro):
    with pytest.raises(ConfiguracaoInvalida, match=erro):
        segredo("CHAVE", amb)


def test_url_escapa_a_senha(tmp_path):
    arq = tmp_path / "senha"
    arq.write_text("a/b@c:d")
    amb = {"BANCO_SENHA_FILE": str(arq), "BANCO_USUARIO": "aurora",
           "BANCO_HOST": "banco", "BANCO_NOME": "aurora"}
    assert url_do_banco(amb) == \
        "postgresql://aurora:a%2Fb%40c%3Ad@banco:5432/aurora"


# --- 2. Imagem e Compose -----------------------------------------

def test_imagem_roda_sem_root_e_sem_segredo():
    final = DOCKERFILE.split("AS construcao")[1]
    assert re.search(r"^USER aurora$", final, re.M)
    envs = " ".join(re.findall(r"ENV[^\n]*(?:\\\n[^\n]*)*", final))
    assert not re.search(r"SENHA|CHAVE|KEY|TOKEN", envs)
    assert ":latest" not in DOCKERFILE
    assert re.search(r"uv==\d+\.\d+\.\d+", DOCKERFILE)


def test_dockerignore_libera_so_o_necessario():
    linhas = (LAB / "Dockerfile.dockerignore").read_text()
    regras = [ln for ln in linhas.splitlines()
              if ln and not ln.startswith("#")]
    assert regras[0] == "*"
    assert not any("segredos" in r or ".env" in r for r in regras)


def test_compose_endurece_o_painel():
    p = COMPOSE["services"]["painel"]
    assert p["read_only"] is True
    assert p["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in p["security_opt"]
    assert all(porta.startswith("127.0.0.1:")
               for porta in p["ports"])
    assert p["depends_on"]["banco"]["condition"] == \
        "service_healthy"
    assert {"test", "start_period"} <= set(p["healthcheck"])
    assert not any(k in p["environment"]
                   for k in ("BANCO_SENHA", "PAINEL_CHAVE"))


def test_banco_fica_fora_da_rede_externa():
    b = COMPOSE["services"]["banco"]
    assert "ports" not in b
    assert "POSTGRES_PASSWORD" not in b["environment"]
    assert all("file" in s for s in COMPOSE["secrets"].values())


def test_segredos_e_estado_fora_do_git():
    ignorado = (LAB / ".gitignore").read_text().split()
    assert {"segredos/", "estado/", "backups/"} <= set(ignorado)


def test_versao_com_defeito_nao_sobe(monkeypatch):
    from cap25 import servidor
    monkeypatch.setenv("AURORA_FALHA_PROPOSITAL", "1")
    with pytest.raises(SystemExit, match="defeito proposital"):
        servidor.montar()


# --- 3. Implantar, reverter e restaurar de verdade -------------

PORTA = "18024"


def docker_ok() -> bool:
    if not shutil.which("docker"):
        return False
    r = subprocess.run(["docker", "info"], capture_output=True)
    return r.returncode == 0


@pytest.fixture(scope="module")
def sh(tmp_path_factory):
    if not docker_ok():
        pytest.skip("Docker indisponível")
    base = dict(os.environ, COMPOSE_PROJECT_NAME="aurora-teste",
                PORTA=PORTA, ESPERA="40",
                ESTADO=str(tmp_path_factory.mktemp("estado")))

    def rodar(*cmd, **extra):
        return subprocess.run(cmd, cwd=LAB, text=True,
                              capture_output=True,
                              env=base | extra)

    rodar("./criar-segredos.sh")
    for v in ("t1", "t2"):
        assert rodar("./construir.sh", v).returncode == 0
    defeito = base.get("BUILD_OPCOES", "") + \
        " --build-arg FALHA_PROPOSITAL=1"
    r = rodar("./construir.sh", "t3", BUILD_OPCOES=defeito)
    assert r.returncode == 0
    yield rodar
    rodar("docker", "compose", "down", "-v", VERSAO="t1")


def get(rota: str, chave: str | None = None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORTA}{rota}")
    if chave:
        req.add_header("Authorization", f"Bearer {chave}")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, None


@pytest.mark.docker
def test_implanta_e_volta_sozinho_quando_falha(sh):
    assert sh("./implantar.sh", "t1").returncode == 0
    assert get("/versao") == (200, {"versao": "t1"})
    chave = (LAB / "segredos/painel_chave.txt").read_text().strip()
    assert get("/precos")[0] == 401
    assert get("/precos", chave)[1]["consultado_em"] == "2026-12-15"

    assert sh("./implantar.sh", "t2").returncode == 0
    assert get("/versao")[1] == {"versao": "t2"}

    ruim = sh("./implantar.sh", "t3")
    assert ruim.returncode == 1
    assert "revertido para t2" in ruim.stderr
    assert get("/versao")[1] == {"versao": "t2"}

    assert sh("./reverter.sh").returncode == 0
    assert get("/versao")[1] == {"versao": "t1"}


@pytest.mark.docker
def test_backup_restaura_num_banco_separado(sh):
    semear = sh("docker", "compose", "run", "--rm", "painel",
                "python", "-m", "cap25.semear", VERSAO="t1")
    assert "25851 chamadas gravadas" in semear.stdout
    arquivo = sh("./backup.sh").stdout.strip()
    assert (LAB / arquivo).stat().st_mode & 0o077 == 0
    restaurado = sh("./restaurar.sh", arquivo)
    assert restaurado.stdout.split()[-1] == "25851"
    (LAB / arquivo).unlink()
