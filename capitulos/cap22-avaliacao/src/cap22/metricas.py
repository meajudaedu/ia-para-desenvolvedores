"""Métricas de uma resposta: recuperação, fundamentação, fatos.

Todas determinísticas: o mesmo texto dá a mesma nota sempre.
"""
import re

from cap14.assistente import citacoes
from cap14.recuperacao import Recuperado

POR_EXTENSO = {"dois": "2", "duas": "2", "três": "3",
               "quatro": "4", "cinco": "5", "seis": "6",
               "sete": "7", "oito": "8", "nove": "9", "dez": "10",
               "doze": "12", "quinze": "15", "vinte": "20",
               "trinta": "30"}
NUMERO = re.compile(r"\d+(?:[.,h:]\d+)*")
PALAVRA = re.compile(r"\b(" + "|".join(POR_EXTENSO) + r")\b")
FRASE = re.compile(r"(?<=[.!?;])\s+")


def numeros(texto: str) -> set[str]:
    """Números de um texto, com os escritos por extenso."""
    texto = re.sub(r"\[\d+\]", " ", texto.lower())
    achados = set(NUMERO.findall(texto))
    extenso = {POR_EXTENSO[p] for p in PALAVRA.findall(texto)}
    return achados | extenso


def posicao(recuperados: list[Recuperado],
            esperados: list[str]) -> int | None:
    """Posição (1, 2...) da primeira fonte esperada, ou None."""
    for i, r in enumerate(recuperados, start=1):
        if set(r.pedaco.fontes) & set(esperados):
            return i
    return None


def fundamentacao(texto: str,
                  recuperados: list[Recuperado]) -> list[str]:
    """Problemas de fundamentação; lista vazia: tudo apoiado.

    Toda frase com número precisa citar, e cada número precisa
    estar numa das fontes que a frase cita.
    """
    problemas = []
    for frase in FRASE.split(texto.strip()):
        nums, cita = numeros(frase), citacoes(frase)
        if nums and not cita:
            problemas.append(f"sem citação: {frase[:40]}")
            continue
        apoio = set()
        for n in cita:
            if 1 <= n <= len(recuperados):
                apoio |= numeros(recuperados[n - 1].pedaco.texto)
        for x in sorted(nums - apoio):
            problemas.append(f"{x} não está na fonte citada")
    return problemas


def fatos_presentes(texto: str, fatos: list[str]) -> int:
    t = " ".join(texto.lower().split())
    return sum(any(v.strip().lower() in t for v in f.split("|"))
               for f in fatos)
