"""Regras fixas: a parte da triagem que não precisa de IA.

Cada regra só entrou depois de acertar 100% nos chamados de
treino e de teste do capítulo 15. Os dados são sintéticos, então
essa precisão é otimista: confira com chamados reais.
"""
import re

FILAS = ("comercial", "financeiro", "fiscal", "logistica",
         "sistema")

REGRAS = {
    "fiscal": r"\bxml\b|\bsefaz\b|\bcfop\b|conting[eê]ncia",
    "financeiro": r"\bboleto|\bpix\b",
    "sistema": r"\berro \d{3}\b|\bapi\b",
    "logistica": r"\bmotorista|\bavaria",
    "comercial": r"\bproposta\b|\bcomiss",
}

ALTA = r"urgente|parad[oa]|\bpar[oa]u\b|n[aã]o consigo"
BAIXA = r"\bd[uú]vida\b|quando puder|sem pressa"


def filas_por_regra(texto: str) -> set[str]:
    t = texto.lower()
    return {fila for fila, padrao in REGRAS.items()
            if re.search(padrao, t)}


def prioridade(texto: str) -> str:
    t = texto.lower()
    if re.search(ALTA, t):
        return "alta"
    if re.search(BAIXA, t):
        return "baixa"
    return "media"
