"""Respostas escritas à mão para rodar o laboratório sem chave.

Não são saídas de modelo. Cada roteiro imita os pedidos de
ferramenta que um modelo faria para uma pergunta, para exercitar
o ciclo, as permissões e a aprovação. Com um modelo real, os
pedidos podem ser outros; o código em volta é que não muda.
"""
import json

from aurora_ia import (ChamadaDeFerramenta, Mensagem,
                       ProvedorSimulado, Resposta)


def _pede(*chamadas: tuple[str, str, dict | str]) -> Resposta:
    return Resposta(
        texto="", modelo="", tokens_entrada=0, tokens_saida=20,
        motivo_parada="ferramenta",
        chamadas=tuple(
            ChamadaDeFerramenta(
                i, nome, a if isinstance(a, str)
                else json.dumps(a, ensure_ascii=False))
            for i, nome, a in chamadas))


def _responde(texto: str) -> Resposta:
    return Resposta(texto=texto, modelo="", tokens_entrada=0,
                    tokens_saida=len(texto) // 4)


def _ultimo_resultado(mensagens: list[Mensagem]) -> dict:
    return json.loads(mensagens[-1].resultados[-1].conteudo)


PEDIDO_SERRA_AZUL = (
    "O Hotel Serra Azul quer 20 galões de detergente neutro. "
    "Tem estoque em Goiânia? Se tiver, já deixa o pedido "
    "encaminhado.")
PEDIDOS_DO_CLIENTE_1 = "Lista os pedidos em aberto do cliente 1."
ESTOQUE_ALCOOL = "Qual o estoque de álcool 70%?"


def _final_serra_azul(mensagens):
    numero = _ultimo_resultado(mensagens)["aprovacao"]
    return _responde(
        "Tem, sim: 300 galões de detergente neutro (LIM-001) em "
        "Goiânia. Deixei o pedido de 20 galões para o Hotel "
        "Serra Azul aguardando aprovação de um gerente "
        f"(aprovação nº {numero}). Ele ainda não foi criado.")


ROTEIROS = {
    PEDIDO_SERRA_AZUL: [
        _pede(("c1", "buscar_clientes", {"termo": "Serra Azul"}),
              ("c2", "consultar_produto",
               {"termo": "detergente neutro"})),
        _pede(("c3", "consultar_estoque", {"sku": "LIM-001"})),
        _pede(("c4", "criar_pedido", {
            "cliente_id": 1,
            "itens": [{"sku": "LIM-001", "quantidade": 20}]})),
        _final_serra_azul,
    ],
    PEDIDOS_DO_CLIENTE_1: [
        _pede(("c1", "listar_pedidos",
               {"cliente_id": 1, "situacao": "aberto"})),
        _responde("Não consigo listar: o cliente 1 não está na "
                  "sua carteira. Se precisar, peça à Helena."),
    ],
    ESTOQUE_ALCOOL: [
        _pede(("c1", "consultar_estoque", {"codigo": "LIM-003"})),
        _pede(("c2", "consultar_estoque", {"sku": "LIM-003"})),
        _responde("Álcool 70% 1 L (LIM-003): 6 frascos em "
                  "Goiânia e 6 em Brasília. Está baixo nos "
                  "dois depósitos."),
    ],
}


def provedor_de_roteiro(pergunta: str) -> ProvedorSimulado:
    if pergunta not in ROTEIROS:
        raise SystemExit(
            "Sem chave, só as perguntas de exemplo têm roteiro:\n"
            + "\n".join(f"  {p}" for p in ROTEIROS))
    passos = list(ROTEIROS[pergunta])

    def proximo(mensagens):
        passo = passos.pop(0)
        return passo(mensagens) if callable(passo) else passo
    return ProvedorSimulado(proximo)
