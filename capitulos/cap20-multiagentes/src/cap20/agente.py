"""O ciclo de um especialista: o do capítulo 17, em miniatura.

Cada especialista começa com um contexto limpo: as instruções
do papel e a tarefa que o coordenador escreveu. Ele não vê a
conversa dos outros. Termina quando chama a ferramenta de
entrega do papel, quando acaba o número de passos ou quando o
orçamento da equipe acaba.
"""
import json
from dataclasses import dataclass, field

from aurora_ia import Mensagem, ResultadoDeFerramenta

from .oficina import Oficina, Recusa, ferramentas_de
from .papeis import Papel


@dataclass
class Orcamento:
    tokens: int
    gastos: int = 0

    def gastar(self, n: int) -> bool:
        self.gastos += n
        return self.gastos <= self.tokens


@dataclass
class Entrega:
    papel: str
    dados: dict | None = None     # argumentos da entrega
    parada: str = "entregue"
    passos: int = 0
    recusas: list[str] = field(default_factory=list)


def trabalhar(papel: Papel, tarefa: str, provedor,
              oficina: Oficina, orcamento: Orcamento,
              registrar=lambda **_: None) -> Entrega:
    entrega = Entrega(papel.nome)
    mensagens = [Mensagem("system", papel.instrucoes),
                 Mensagem("user", tarefa)]
    ferramentas = ferramentas_de(papel)
    for passo in range(1, papel.max_passos + 1):
        entrega.passos = passo
        r = provedor.gerar(mensagens, ferramentas=ferramentas)
        gasto = r.tokens_entrada + r.tokens_saida
        if not orcamento.gastar(gasto):
            entrega.parada = "orçamento esgotado"
            return entrega
        if not r.chamadas:
            entrega.parada = "terminou sem entregar"
            return entrega
        mensagens.append(r.como_mensagem())
        resultados = []
        for ch in r.chamadas:
            args = json.loads(ch.argumentos)
            if ch.nome == papel.final:
                entrega.dados = args
                registrar(evento="entrega", dados=args)
                return entrega
            try:
                saida = oficina.executar(ch.nome, args)
                erro = False
            except Recusa as e:
                saida, erro = f"recusado: {e}", True
                entrega.recusas.append(str(e))
            registrar(evento="ferramenta", nome=ch.nome,
                      args=_resumo(args), erro=erro)
            resultados.append(
                ResultadoDeFerramenta(ch.id, saida, erro))
        mensagens.append(Mensagem("user", "",
                                  resultados=tuple(resultados)))
    entrega.parada = "passos esgotados"
    return entrega


def _resumo(args: dict) -> dict:
    """O rastro guarda o caminho, não o arquivo inteiro."""
    return {k: (v if len(str(v)) < 80 else f"{len(str(v))} car.")
            for k, v in args.items()}
