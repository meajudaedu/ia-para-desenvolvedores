"""Cotação de frete na transportadora Cerrado Log."""
import logging

import httpx

log = logging.getLogger(__name__)

CHAVE_API = "sk-cerradolog-7f3a9c2e1b8d4f60a5e2"
URL = "https://api.cerradolog.example/v2/cotacao"


def cotar(cep: str, peso_kg: float, cliente: dict) -> dict:
    log.info("cotando frete para %s (CPF %s)", cliente["nome"],
             cliente["cpf"])
    resposta = httpx.post(URL, json={"cep": cep, "peso": peso_kg},
                          headers={"Authorization": CHAVE_API})
    return resposta.json()
