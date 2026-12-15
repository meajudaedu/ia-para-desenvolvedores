"""Processa uma pasta de documentos e, se pedido, envia os prontos.

    uv run python -m p2.processar
    uv run python -m p2.processar --entrada caixa/ --enviar URL

Sem AURORA_PROVEDOR (ou com "simulado"), as leituras vêm de
dados/leituras.yaml, escritas à mão. Com um provedor real,
informe AURORA_MODELO; --gravar guarda as leituras novas.
O segredo do webhook vem de P2_SEGREDO_WEBHOOK.
"""
import argparse
import os
from collections import Counter
from pathlib import Path

import httpx
import yaml
from aurora_ia import criar_provedor

from . import banco, envio, extrator, leituras
from .conjunto import DADOS, HOJE


class Gravador:
    """Passa a chamada ao provedor real e guarda a leitura."""

    def __init__(self, provedor) -> None:
        self.provedor, self.respostas = provedor, {}

    def gerar(self, mensagens, **opcoes):
        r = self.provedor.gerar(mensagens, **opcoes)
        self.respostas[mensagens[1].anexos[0].nome] = r.texto
        return r

    def salvar(self, arquivo: Path, origem: str) -> None:
        d = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
        for nome, texto in self.respostas.items():
            d["leituras"][nome] = {"resposta": texto}
        d["origem"] += f" Leituras com 'resposta': {origem}."
        arquivo.write_text(yaml.safe_dump(d, allow_unicode=True,
                                          width=66),
                           encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--entrada", type=Path,
                   default=DADOS / "documentos")
    p.add_argument("--banco", default="trabalho/p2.sqlite")
    p.add_argument("--enviar", metavar="URL")
    p.add_argument("--gravar", action="store_true")
    a = p.parse_args()
    nome = os.environ.get("AURORA_PROVEDOR", "simulado")
    if nome == "simulado":
        provedor, modelo = leituras.provedor(), "gravado"
    else:
        provedor = criar_provedor(nome)
        modelo = os.environ["AURORA_MODELO"]
        if a.gravar:
            provedor = Gravador(provedor)
    Path(a.banco).parent.mkdir(parents=True, exist_ok=True)
    con = banco.abrir(a.banco)
    contagem = Counter()
    for caminho in sorted(a.entrada.iterdir()):
        r = extrator.processar(con, caminho, provedor, modelo, HOJE)
        contagem[r.destino if r.novo else "repetido"] += 1
        if r.novo and r.motivos:
            print(f"{r.arquivo}: {r.destino}; "
                  f"{'; '.join(r.motivos)}")
    print(dict(contagem))
    if isinstance(provedor, Gravador):
        provedor.salvar(DADOS / "leituras.yaml", f"{nome} {modelo}")
    if a.enviar:
        segredo = os.environ["P2_SEGREDO_WEBHOOK"].encode()
        with httpx.Client() as cliente:
            r = envio.enviar(con, a.enviar, segredo, cliente)
        print(f"enviados {len(r.enviados)}, falharam "
              f"{len(r.falharam)}, desistiu de {len(r.desistiu)}")


if __name__ == "__main__":
    main()
