"""Passos escritos à mão para rodar sem chave.

Não são saídas de modelo: imitam os pedidos de ferramenta que
um modelo faria para a pergunta do capítulo 11, agora com o nome
que o servidor MCP publica (solicitar_pedido).
"""
import json

from aurora_ia import (ChamadaDeFerramenta, ProvedorSimulado,
                       Resposta)

PERGUNTA = (
    "O Hotel Serra Azul quer 20 galões de detergente neutro. "
    "Tem estoque em Goiânia? Se tiver, já deixa o pedido "
    "encaminhado.")


def _pede(*chamadas: tuple[str, dict]) -> Resposta:
    return Resposta(
        texto="", modelo="", tokens_entrada=0, tokens_saida=20,
        motivo_parada="ferramenta",
        chamadas=tuple(
            ChamadaDeFerramenta(f"c{i}", nome, json.dumps(a))
            for i, (nome, a) in enumerate(chamadas, 1)))


def _final(mensagens) -> Resposta:
    ultimo = mensagens[-1].resultados[-1]
    estoque = "Tem estoque: 300 galões de LIM-001 em Goiânia. "
    if ultimo.erro:
        fim = ("Não consegui encaminhar o pedido: esta conexão "
               "não tem permissão para registrar pedidos.")
    else:
        n = json.loads(ultimo.conteudo)["aprovacao"]
        fim = ("O pedido de 20 galões aguarda a aprovação de "
               f"um gerente (nº {n}); ainda não existe.")
    return Resposta(texto=estoque + fim, modelo="",
                    tokens_entrada=0, tokens_saida=40)


def provedor_de_roteiro() -> ProvedorSimulado:
    passos = [
        _pede(("buscar_clientes", {"termo": "Serra Azul"}),
              ("consultar_produto",
               {"termo": "detergente neutro"})),
        _pede(("consultar_estoque", {"sku": "LIM-001"})),
        _pede(("solicitar_pedido", {
            "cliente_id": 1,
            "itens": [{"sku": "LIM-001", "quantidade": 20}]})),
        _final,
    ]

    def proximo(mensagens):
        passo = passos.pop(0)
        return passo(mensagens) if callable(passo) else passo
    return ProvedorSimulado(proximo)
