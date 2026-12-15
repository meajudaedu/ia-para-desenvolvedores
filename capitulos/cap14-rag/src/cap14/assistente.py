"""O assistente do manual: recupera, decide, gera e confere.

Três portas para "não encontrei": a nota da recuperação abaixo do
limiar (nem chama o modelo), o modelo dizer que o contexto não
basta e uma resposta sem citação válida.
"""
import re
from dataclasses import dataclass, field

from aurora_ia import Mensagem
from cap07.biblioteca import Prompt, renderizar

from .recuperacao import Recuperado, Recuperador

NAO_ENCONTREI = ("Não encontrei isso no manual do colaborador. "
                 "Fale com o RH pelo portal.")
SINAL = "NAO_ENCONTREI"


@dataclass(frozen=True)
class Resposta:
    texto: str
    situacao: str    # respondida, abaixo_do_limiar,
                     # modelo_sem_base ou sem_citacao_valida
    fontes: list[str] = field(default_factory=list)
    recuperados: list[Recuperado] = field(default_factory=list)


def montar_contexto(recuperados: list[Recuperado]) -> str:
    blocos = []
    for n, r in enumerate(recuperados, start=1):
        p = r.pedaco
        blocos.append(
            f'<fonte n="{n}" documento="{p.documento}" '
            f'secao="{p.secoes[0]}" atualizado="{p.atualizado}">'
            f"\n{p.texto}\n</fonte>")
    return "\n".join(blocos)


def citacoes(texto: str) -> set[int]:
    return {int(n) for n in re.findall(r"\[(\d+)\]", texto)}


class Assistente:
    def __init__(self, recuperador: Recuperador, provedor,
                 prompt: Prompt, modelo: str,
                 limiar: float, k: int = 4) -> None:
        self.recuperador, self.provedor = recuperador, provedor
        self.prompt, self.modelo = prompt, modelo
        self.limiar, self.k = limiar, k

    def perguntar(self, pergunta: str, perfil: str) -> Resposta:
        achados = self.recuperador.buscar(pergunta, perfil,
                                          self.k)
        melhor = max((a.nota for a in achados), default=0.0)
        if melhor < self.limiar:
            return Resposta(NAO_ENCONTREI, "abaixo_do_limiar",
                            recuperados=achados)
        mensagens: list[Mensagem] = renderizar(
            self.prompt, contexto=montar_contexto(achados),
            pergunta=pergunta)
        r = self.provedor.gerar(mensagens, modelo=self.modelo,
                                max_tokens=self.prompt.max_tokens)
        if SINAL in r.texto:
            return Resposta(NAO_ENCONTREI, "modelo_sem_base",
                            recuperados=achados)
        usadas = citacoes(r.texto)
        validas = set(range(1, len(achados) + 1))
        if not usadas or not usadas <= validas:
            return Resposta(NAO_ENCONTREI, "sem_citacao_valida",
                            recuperados=achados)
        fontes = []
        for n in sorted(usadas):
            p = achados[n - 1].pedaco
            fontes.append(f"[{n}] {p.documento} > {p.secoes[0]} "
                          f"(revisado em {p.atualizado})")
        return Resposta(r.texto, "respondida", fontes, achados)
