"""Verificações determinísticas sobre a resposta de um prompt.

Cada verificação é um dicionário de uma chave no casos.yaml:
    {json: true}                     a resposta é um JSON válido
    {igual: [campo, valor]}          campo do JSON tem esse valor
    {min_itens: [campo, n]}          lista com pelo menos n itens
    {contem: texto}                  aparece (ignora maiúsculas)
    {nao_contem: texto}              não aparece
    {uma_de: [a, b, c]}              resposta inteira é uma delas
    {max_palavras: n}                no máximo n palavras
"""
import json
from typing import Any


def extrair_json(texto: str) -> Any:
    """Aceita JSON puro ou dentro de uma cerca ```json."""
    t = texto.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(t)


def _campo(texto: str, caminho: str) -> Any:
    valor = extrair_json(texto)
    for parte in caminho.split("."):
        valor = valor[parte]
    return valor


def verificar(texto: str, regra: dict) -> str | None:
    """Devolve None se passou, ou a explicação da falha."""
    (tipo, arg), = regra.items()
    try:
        match tipo:
            case "json":
                extrair_json(texto)
                ok = True
            case "igual":
                ok = _campo(texto, arg[0]) == arg[1]
            case "min_itens":
                ok = len(_campo(texto, arg[0])) >= arg[1]
            case "contem":
                ok = arg.lower() in texto.lower()
            case "nao_contem":
                ok = arg.lower() not in texto.lower()
            case "uma_de":
                ok = texto.strip().lower() in arg
            case "max_palavras":
                ok = len(texto.split()) <= arg
            case _:
                return f"verificação desconhecida: {tipo}"
    except (ValueError, KeyError, TypeError, IndexError) as e:
        return f"{tipo}: {type(e).__name__}"
    return None if ok else f"{tipo} {arg!r}"
