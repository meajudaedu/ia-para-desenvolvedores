"""Avaliação automática das respostas: notas de 0 a 1 e aderência ao formato pedido."""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from .tarefas import GABARITO_EXTRACAO, TESTES_FRETE

BLOCO_PYTHON = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S)


def extrair_codigo(resposta: str) -> tuple[str, bool]:
    """Devolve o código e se a resposta veio só com o bloco pedido (aderência)."""
    blocos = BLOCO_PYTHON.findall(resposta)
    if not blocos:
        return resposta.strip(), False
    fora_do_bloco = BLOCO_PYTHON.sub("", resposta).strip()
    return blocos[0], fora_do_bloco == ""


def avaliar_programacao(resposta: str, timeout: float = 10.0):
    """Roda o código gerado com os testes ocultos, num processo
    separado e com limite de tempo. Devolve (nota, aderente, detalhe).

    ATENÇÃO: um processo separado não é uma sandbox. O código do
    modelo pode ler arquivos e acessar a rede. Em produção, use um
    container descartável e sem rede (capítulo 23).
    """
    codigo, aderente = extrair_codigo(resposta)
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / "teste_frete.py"
        programa = codigo + "\n\n" + TESTES_FRETE
        arquivo.write_text(programa, encoding="utf-8")
        comando = [sys.executable, "-I", str(arquivo)]
        try:
            r = subprocess.run(comando, cwd=pasta, text=True,
                               capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return 0.0, aderente, "tempo esgotado"
    if r.returncode == 0 and "OK" in r.stdout:
        return 1.0, aderente, "todos os testes passaram"
    linhas = r.stderr.strip().splitlines() or ["erro sem mensagem"]
    return 0.0, aderente, linhas[-1][:120]


def extrair_json(resposta: str) -> tuple[dict | None, bool]:
    texto = resposta.strip()
    if texto.startswith("```"):
        texto = re.sub(
            r"^```(?:json)?\s*|```$", "", texto
        ).strip()
    try:
        return json.loads(texto), True
    except json.JSONDecodeError:
        trecho = re.search(r"\{.*\}", resposta, re.S)
        if trecho:
            try:
                return json.loads(trecho.group(0)), False
            except json.JSONDecodeError:
                pass
    return None, False


def avaliar_extracao(resposta: str) -> tuple[float, bool, str]:
    """Nota = fração de campos certos (cliente, entrega e cada item com sku e quantidade)."""
    dados, aderente = extrair_json(resposta)
    if not isinstance(dados, dict):
        return 0.0, False, "JSON inválido"
    certos, total = 0, 2 + len(GABARITO_EXTRACAO["itens"])
    certos += (
        str(dados.get("cliente", "")).strip().lower()
        == GABARITO_EXTRACAO["cliente"].lower()
    )
    certos += (
        dados.get("entrega_ate")
        == GABARITO_EXTRACAO["entrega_ate"]
    )
    recebidos = {
        (str(i.get("sku", "")).upper(), i.get("quantidade"))
        for i in dados.get("itens", [])
        if isinstance(i, dict)
    }
    certos += sum(
        (i["sku"], i["quantidade"]) in recebidos
        for i in GABARITO_EXTRACAO["itens"]
    )
    return (
        round(certos / total, 2),
        aderente,
        f"{certos} de {total} campos certos",
    )
