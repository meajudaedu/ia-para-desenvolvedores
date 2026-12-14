"""Classificador de chamados com uma LLM, por meio de qualquer provedor da Aurora."""
from aurora_ia import Mensagem, ProvedorLLM, Resposta

from .dados import CATEGORIAS

INSTRUCOES = (
    "Você classifica chamados de clientes de uma distribuidora. "
    "Responda com UMA palavra, sem pontuação, escolhida desta lista: " + ", ".join(CATEGORIAS) + ". "
    "financeiro = boletos, pagamentos, cobranças, crédito; logistica = entregas, avarias, devoluções, prazos; "
    "sistema = portal, site, aplicativo, login, integrações; comercial = preços, orçamentos, estoque, contratos. "
    "Se o chamado falar de mais de um assunto, escolha o que precisa de ação primeiro."
)


def classificar(provedor: ProvedorLLM, texto: str, *, modelo: str) -> tuple[str, Resposta]:
    """Devolve a categoria e a resposta bruta (para contar tokens e custo).

    A resposta do modelo é tratada como dado não confiável: se não for uma das
    categorias válidas, o chamado fica como "indefinido" e vai para um humano.
    """
    resposta = provedor.gerar([Mensagem("system", INSTRUCOES), Mensagem("user", texto)],
                              modelo=modelo, max_tokens=10)
    palavra = resposta.texto.strip().lower().strip(".!\"' ")
    palavra = palavra.replace("logística", "logistica")
    return (palavra if palavra in CATEGORIAS else "indefinido"), resposta
