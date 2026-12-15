"""O rascunho de resposta: recupera, gera e confere.

Reaproveita o recuperador e a montagem de contexto do capítulo 14,
sempre com o público de quem vai ler a resposta (o cliente só
enxerga documentos "todos"). As conferências não bloqueiam: viram
alertas para o atendente, que decide de qualquer jeito.
"""
import re
from dataclasses import dataclass, field

from cap07.biblioteca import Prompt, renderizar
from cap14.assistente import SINAL, citacoes, montar_contexto
from cap14.recuperacao import Recuperador
from cap23.defesas import problemas_da_resposta
from cap23.detector import suspeito

LEITOR = "colaborador"   # perfil do cap. 14 que só vê "todos"
NUMERO = re.compile(r"\d+(?:[.,]\d+)*")
OFICIAIS = {"atendimento@aurora.example"}
DOMINIOS = {"aurora.example"}


@dataclass(frozen=True)
class Sugestao:
    situacao: str            # sugestao, sem_base ou remetente
    texto: str | None = None
    fontes: list[str] = field(default_factory=list)
    alertas: list[str] = field(default_factory=list)


def numeros(texto: str) -> set[str]:
    sem_citacao = re.sub(r"\[\d+\]", "", texto)
    return {n.rstrip(".,") for n in NUMERO.findall(sem_citacao)}


class Sugeridor:
    def __init__(self, recuperador: Recuperador, provedor,
                 prompt: Prompt, modelo: str, limiar: float,
                 k: int = 3, oficiais=OFICIAIS,
                 dominios=DOMINIOS) -> None:
        self.recuperador, self.provedor = recuperador, provedor
        self.prompt, self.modelo = prompt, modelo
        self.limiar, self.k = limiar, k
        self.oficiais, self.dominios = oficiais, dominios

    def sugerir(self, chamado: str, pedido: str) -> Sugestao:
        alertas = (["o chamado parece conter instruções para o "
                    "assistente"] if suspeito(chamado) else [])
        achados = self.recuperador.buscar(chamado, LEITOR, self.k)
        if max([a.nota for a in achados] or [0]) < self.limiar:
            return Sugestao("sem_base", alertas=alertas)
        contexto = montar_contexto(achados)
        r = self.provedor.gerar(
            renderizar(self.prompt, contexto=contexto,
                       pedido=pedido, chamado=chamado),
            modelo=self.modelo, max_tokens=self.prompt.max_tokens)
        usadas = citacoes(r.texto)
        if SINAL in r.texto or not usadas or not usadas <= set(
                range(1, len(achados) + 1)):
            return Sugestao("sem_base", alertas=alertas)
        soltos = numeros(r.texto) - numeros(contexto + pedido)
        if soltos:
            alertas.append(
                "números que não estão nas fontes nem no "
                "pedido: " + ", ".join(sorted(soltos)))
        alertas += problemas_da_resposta(r.texto, self.oficiais,
                                         self.dominios)
        fontes = [f"[{n}] {achados[n - 1].pedaco.id}"
                  for n in sorted(usadas)]
        return Sugestao("sugestao", r.texto, fontes, alertas)
