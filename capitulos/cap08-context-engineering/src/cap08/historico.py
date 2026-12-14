"""Histórico da conversa: turnos recentes inteiros, antigos
resumidos."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from aurora_ia import Mensagem, ProvedorLLM


@dataclass(frozen=True)
class Turno:
    papel: str      # "user" ou "assistant"
    texto: str


Resumidor = Callable[[Sequence[Turno]], str]


def resumo_extrativo(turnos: Sequence[Turno],
                     limite: int = 120) -> str:
    """Sem modelo: guarda o começo de cada fala do usuário.

    É barato e não inventa nada, mas perde as decisões, que
    costumam estar nas respostas do assistente.
    """
    linhas = []
    for t in turnos:
        if t.papel != "user":
            continue
        texto = " ".join(t.texto.split())
        if len(texto) > limite:
            texto = texto[:limite].rsplit(" ", 1)[0] + "…"
        linhas.append(f"- Usuário: {texto}")
    return "\n".join(linhas)


INSTRUCOES_RESUMO = (
    "Resuma a conversa abaixo para outro assistente continuar o "
    "trabalho. Guarde decisões tomadas, valores combinados, "
    "arquivos citados e perguntas sem resposta. Descarte "
    "cumprimentos e explicações que não mudaram nada. No máximo "
    "oito linhas, em tópicos.")


def resumidor_com_modelo(provedor: ProvedorLLM, modelo: str,
                         max_tokens: int = 400) -> Resumidor:
    def resumir(turnos: Sequence[Turno]) -> str:
        conversa = "\n".join(f"{t.papel}: {t.texto}"
                             for t in turnos)
        r = provedor.gerar(
            [Mensagem("system", INSTRUCOES_RESUMO),
             Mensagem("user", f"<conversa>\n{conversa}\n"
                              "</conversa>")],
            modelo=modelo, max_tokens=max_tokens)
        return r.texto.strip()
    return resumir


def dividir(historico: Sequence[Turno], manter: int
            ) -> tuple[list[Turno], list[Turno]]:
    """Separa antigos e recentes; os recentes começam pelo
    usuário, porque as APIs esperam essa alternância."""
    corte = max(0, len(historico) - manter)
    while corte < len(historico) and \
            historico[corte].papel != "user":
        corte += 1
    return list(historico[:corte]), list(historico[corte:])
