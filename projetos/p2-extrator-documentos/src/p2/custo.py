"""Custo estimado por documento e por mês (capítulo 24).

    uv run python -m p2.custo

Tokens de imagem pela regra da Anthropic: cerca de
(largura/28) x (altura/28), com a imagem reduzida a 1.568 pixels
no lado maior. Página de PDF: estimada como uma página A4 nesse
tamanho. A OpenAI conta imagens de outro jeito; confira na página
de preços antes de comparar.
"""
from math import ceil

from aurora_ia import tokens_aproximados
from cap07.biblioteca import renderizar
from cap12.triagem import PROMPT
from cap24.precos import carregar as carregar_precos
from cap24.viabilidade import estimar_mensal
from PIL import Image

from . import leituras
from .conjunto import DADOS, carregar

DOCUMENTOS_DIA = 60
DIAS = 22
LADO_MAXIMO = 1568
PAGINA_A4 = (1109, 1568)
MODELOS = ("claude-sonnet-5-5", "claude-haiku-5-5")


def tokens_imagem(largura: int, altura: int) -> int:
    escala = min(1, LADO_MAXIMO / max(largura, altura))
    return (ceil(largura * escala / 28)
            * ceil(altura * escala / 28))


def tokens_documento(nome: str) -> int:
    if nome.endswith(".pdf"):
        return tokens_imagem(*PAGINA_A4)
    with Image.open(DADOS / "documentos" / nome) as img:
        return tokens_imagem(*img.size)


def medir() -> tuple[int, int]:
    """Tokens médios de entrada e de saída por documento."""
    texto = sum(tokens_aproximados(m.conteudo)
                for m in renderizar(PROMPT, arquivo="x.png"))
    docs = carregar()
    entrada = sum(texto + tokens_documento(d["arquivo"])
                  for d in docs)
    saida = sum(tokens_aproximados(t)
                for t in leituras.respostas().values())
    return entrada // len(docs), saida // len(docs)


def main() -> None:
    tabela = carregar_precos()
    entrada, saida = medir()
    print(f"média por documento: {entrada} tokens de entrada, "
          f"{saida} de saída")
    print(f"volume: {DOCUMENTOS_DIA} documentos por dia, {DIAS} "
          f"dias; preços de {tabela.consultado_em}")
    for modelo in MODELOS:
        preco = tabela.modelos[modelo]
        um = estimar_mensal(preco, 1, 1, entrada, saida)
        mes = estimar_mensal(preco, DOCUMENTOS_DIA, DIAS, entrada,
                             saida)
        print(f"  {modelo:18} US$ {um:.5f} por documento, "
              f"US$ {mes:.2f} por mês")


if __name__ == "__main__":
    main()
