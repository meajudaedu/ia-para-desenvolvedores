"""Testes sugeridos pelo modelo e executados de verdade.

Quando a branch muda código sem mudar teste, o assistente pede ao
modelo testes para as regras da descrição (prompt gerar-testes) e
roda esses testes numa cópia do repositório. O teste nunca entra
na branch: vai para .revisor/ e para o relatório.

Um teste sugerido que falha é ponto de atenção, não bloqueio:
pode ser defeito no código ou no teste, e quem decide é a pessoa.
Rodar código escrito por um modelo pede isolamento; aqui, uma
cópia em pasta temporária e um tempo limite. No CI, rode dentro
de um contêiner sem rede (capítulo 23).
"""
import ast
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from cap07.biblioteca import carregar, renderizar

from .apontamentos import Apontamento
from .repo import conteudo

PROMPT = carregar("gerar-testes", 1)
PROIBIDOS = {"socket", "requests", "httpx", "urllib",
             "subprocess", "shutil", "ctypes"}
BLOCO = re.compile(r"```python\n(.*?)```", re.S)


@dataclass
class Execucao:
    arquivo: str            # código de origem
    teste: Path | None      # cópia guardada em .revisor/
    situacao: str           # passou, falhou, descartado
    detalhes: list[str]


def extrair_codigo(texto: str) -> str | None:
    m = BLOCO.search(texto)
    return m.group(1) if m else None


def conferir_codigo(codigo: str) -> str | None:
    """Motivo para descartar o teste, ou None se pode rodar."""
    try:
        arvore = ast.parse(codigo)
    except SyntaxError as e:
        return f"não compila (linha {e.lineno})"
    for no in ast.walk(arvore):
        nomes = []
        if isinstance(no, ast.Import):
            nomes = [a.name for a in no.names]
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes = [no.module]
        for nome in nomes:
            if nome.split(".")[0] in PROIBIDOS:
                return f"importa {nome}, que não é permitido"
    if not any(isinstance(n, ast.FunctionDef)
               and n.name.startswith("test_")
               for n in arvore.body):
        return "nenhuma função de teste"
    return None


def rodar(repo: Path, nome: str, codigo: str,
          tempo: int = 60) -> tuple[str, list[str]]:
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "repo"
        ignorar = shutil.ignore_patterns(".git", ".revisor",
                                         "__pycache__")
        shutil.copytree(repo, copia, ignore=ignorar)
        destino = copia / "tests" / nome
        destino.write_text(codigo, encoding="utf-8")
        xml = Path(tmp) / "resultado.xml"
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "-q",
                 "-p", "no:cacheprovider", f"--junitxml={xml}",
                 f"tests/{nome}"],
                cwd=copia, capture_output=True, text=True,
                timeout=tempo)
        except subprocess.TimeoutExpired:
            return "falhou", [
                f"passou do tempo limite ({tempo} s)"]
        falhas = _falhas(xml) if xml.exists() else []
    resumo = (r.stdout.strip().splitlines() or ["?"])[-1]
    return ("passou" if r.returncode == 0 else "falhou",
            falhas or [resumo])


def _falhas(xml: Path) -> list[str]:
    """Nome e primeira linha da mensagem de cada teste que falhou."""
    saida = []
    for caso in ET.parse(xml).iter("testcase"):
        for erro in list(caso):
            if erro.tag in ("failure", "error"):
                msg = (erro.get("message") or "").splitlines()
                saida.append(f"{caso.get('name')}: "
                             f"{(msg or ['?'])[0][:70]}")
    return saida


def sugerir(repo: Path, arquivos: list[str], descricao: str,
            provedor, modelo: str) -> tuple[list[Execucao], list]:
    execucoes, respostas = [], []
    guardar = repo / ".revisor" / "testes-sugeridos"
    for caminho in arquivos:
        msgs = renderizar(PROMPT, codigo=conteudo(repo, caminho),
                          regras=descricao)
        r = provedor.gerar(msgs, modelo=modelo,
                           max_tokens=PROMPT.max_tokens)
        respostas.append(r)
        codigo = extrair_codigo(r.texto)
        motivo = ("sem bloco de código" if codigo is None
                  else conferir_codigo(codigo))
        if motivo:
            execucoes.append(Execucao(caminho, None, "descartado",
                                      [motivo]))
            continue
        nome = f"test_sugerido_{Path(caminho).stem}.py"
        situacao, detalhes = rodar(repo, nome, codigo)
        guardar.mkdir(parents=True, exist_ok=True)
        (guardar / nome).write_text(codigo, encoding="utf-8")
        execucoes.append(Execucao(caminho, guardar / nome, situacao,
                                  detalhes))
    return execucoes, respostas


def como_apontamentos(execucoes: list[Execucao]) -> list[Apontamento]:
    saida = []
    for e in execucoes:
        if e.situacao == "falhou":
            for d in e.detalhes:
                saida.append(Apontamento(
                    "teste", "atencao", "teste-falhou", e.arquivo,
                    None, f"teste sugerido falhou: {d}",
                    "confira se o defeito está no código ou no "
                    "teste"))
        elif e.situacao == "passou":
            saida.append(Apontamento(
                "teste", "info", "teste-passou", e.arquivo, None,
                "os testes sugeridos passaram; veja se valem "
                "entrar na branch"))
        else:
            saida.append(Apontamento(
                "teste", "info", "teste-descartado", e.arquivo, None,
                f"teste sugerido descartado: {e.detalhes[0]}"))
    return saida
