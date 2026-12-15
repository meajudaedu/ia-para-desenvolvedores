"""Simula o portal de clientes mandando chamados por webhook.

    uv run python -m cap16.portal --quantos 20
    uv run python -m cap16.portal --url \\
        http://127.0.0.1:5678/webhook/triagem --n8n

Manda os chamados assinados, depois repete o primeiro (como faz
um portal que não recebeu a resposta a tempo) e manda um com a
assinatura errada.
"""
import argparse
import json
import os
import random
import time

import httpx

from .api import assinatura
from .classificador import DADOS, ler

URL = "http://127.0.0.1:8016/webhooks/portal/chamados"


def chamados(quantos: int) -> list[dict]:
    textos, _ = ler(DADOS / "teste.csv")
    escolhidos = random.Random(16).sample(textos, quantos)
    return [{"id_externo": f"P-{1001 + i}",
             "cliente": "Mercado Bom Preço", "texto": t}
            for i, t in enumerate(escolhidos)]


def enviar(cliente: httpx.Client, url: str, segredo: bytes,
           chamado: dict, token: str | None = None,
           estragar: bool = False) -> httpx.Response:
    corpo = json.dumps(chamado, ensure_ascii=False).encode()
    ts = str(int(time.time()))
    assin = assinatura(segredo, ts, corpo)
    if estragar:
        assin = assin[:-4] + "0000"
    cab = {"Content-Type": "application/json",
           "X-Aurora-Timestamp": ts, "X-Aurora-Assinatura": assin}
    if token:
        cab["X-Aurora-Token"] = token
    return cliente.post(url, content=corpo, headers=cab)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default=URL)
    p.add_argument("--quantos", type=int, default=20)
    p.add_argument("--n8n", action="store_true",
                   help="manda também o token do webhook do n8n")
    args = p.parse_args()
    segredo = os.environ["AURORA_WEBHOOK_SEGREDO"].encode()
    token = os.environ["AURORA_N8N_WEBHOOK_TOKEN"] \
        if args.n8n else None
    lista = chamados(args.quantos)
    with httpx.Client(timeout=10) as cliente:
        for c in lista:
            r = enviar(cliente, args.url, segredo, c, token)
            print(c["id_externo"], r.status_code, r.text[:50])
        r = enviar(cliente, args.url, segredo, lista[0], token)
        print("repetido", lista[0]["id_externo"], r.status_code,
              r.text[:50])
        r = enviar(cliente, args.url, segredo, lista[1], token,
                   estragar=True)
        print("assinatura errada", r.status_code, r.text[:50])


if __name__ == "__main__":
    main()
