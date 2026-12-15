"""Passos escritos à mão para rodar o laboratório sem chave.

Não são saídas de modelo. Cada roteiro imita os pedidos que um
modelo faria para um chamado, para exercitar o ciclo, os limites
e o rastro. Com um modelo real os passos mudam; o código em volta
do modelo é o mesmo.
"""
import json

from aurora_ia import (ChamadaDeFerramenta, ProvedorSimulado,
                       Resposta)


def pede(*chamadas: tuple[str, dict]) -> Resposta:
    return Resposta(
        texto="", modelo="", tokens_entrada=0, tokens_saida=30,
        motivo_parada="ferramenta",
        chamadas=tuple(
            ChamadaDeFerramenta(
                f"c{i}", nome, json.dumps(a, ensure_ascii=False))
            for i, (nome, a) in enumerate(chamadas, 1)))


CHAMADOS = {
    "credito": (
        "O Rafael tentou criar um pedido para um cliente e o "
        "portal mostrou ERR-CRED-403. É erro do sistema?"),
    "email": "bom dia, jobs de e-mail parados há 105 minutos",
    "portal": "o portal está lento hoje?",
}

_CREDITO = [
    pede(("buscar_documentacao", {"consulta": "ERR-CRED-403"})),
    pede(("responder", {
        "texto": (
            "Não é erro do sistema. ERR-CRED-403 significa que "
            "o cliente está com crédito bloqueado por título "
            "atrasado há mais de 15 dias; o pedido não é criado "
            "e o cliente só compra à vista até regularizar. O "
            "motivo aparece para o vendedor no portal."),
        "fontes": ["erros-da-api.md#ERR-CRED-403"]})),
]

_EMAIL = [
    pede(("consultar_servico", {"servico": "fila-de-jobs"})),
    pede(("buscar_logs", {"servico": "fila-de-jobs",
                          "codigo": None, "limite": 5})),
    pede(("anotar", {"nota": (
        "Fila email: 1240 jobs parados e 37 mortos. O servidor "
        "de e-mail recusa a autenticação (EMAIL-SMTP-535) desde "
        "07:55; último erro 09:38.")})),
    pede(("buscar_documentacao",
          {"consulta": "fila de mortos reprocessar job"}),
         ("buscar_documentacao",
          {"consulta": "severidade plantão incidente"})),
    pede(("anotar", {"nota": (
        "Reprocessar: corrigir a causa e rodar make reprocessar"
        " FILA=email (filas-e-jobs.md#Reprocessar). Severidade:"
        " SEV2, erro importante com contorno.")})),
    pede(("escalar", {"severidade": "SEV2", "resumo": (
        "Envio de e-mail parado desde 07:55: o servidor de "
        "e-mail recusa a autenticação (EMAIL-SMTP-535). A fila "
        "email tem 1240 jobs parados e 37 na fila de mortos. "
        "Hipótese a confirmar: credencial do SMTP vencida ou "
        "trocada. Depois de corrigir, reprocessar com make "
        "reprocessar FILA=email. Não mexi em nada.")})),
]

_PORTAL = [
    pede(("consultar_servico", {"servico": "portal"})),
    pede(("consultar_servico", {"servico": "portal"})),
    pede(("consultar_servico", {"servico": "portal"})),
]

ROTEIROS = {"credito": _CREDITO, "email": _EMAIL,
            "portal": _PORTAL}


def provedor_de_roteiro(nome: str) -> ProvedorSimulado:
    passos = list(ROTEIROS[nome])
    return ProvedorSimulado(lambda _: passos.pop(0))
