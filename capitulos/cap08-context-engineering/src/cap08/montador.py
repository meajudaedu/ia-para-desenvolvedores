"""Monta o contexto de cada chamada dentro de um orçamento.

Ordem de entrada quando falta espaço: o obrigatório primeiro
(instruções, regras do projeto e pergunta), depois estado da
tarefa, a última troca de mensagens, trechos de documentos, os
outros turnos recentes, memória e o resumo dos turnos antigos.

Ordem no texto final: o que não muda fica no começo (aproveita
o cache), os dados longos no meio e a pergunta no fim, com o
trecho mais relevante logo antes dela.
"""
from collections.abc import Sequence
from dataclasses import dataclass, field

from aurora_ia import Mensagem

from .contagem import Contador
from .documentos import Buscador
from .historico import Resumidor, Turno, dividir
from .historico import resumo_extrativo

INSTRUCOES = (
    "Você é o assistente de desenvolvimento da Distribuidora "
    "Aurora. Responde dúvidas do time sobre regras de negócio e "
    "código, sempre com base nas regras do projeto e nos "
    "documentos fornecidos.")


class OrcamentoEstourado(Exception):
    """O obrigatório não cabe; cortar regras não é opção."""


@dataclass
class Linha:
    bloco: str
    tokens: int
    situacao: str     # entrou, cortado, resumido ou fora


@dataclass
class Contexto:
    mensagens: list[Mensagem]
    relatorio: list[Linha]
    orcamento: int

    @property
    def usados(self) -> int:
        return sum(linha.tokens for linha in self.relatorio
                   if linha.situacao != "fora")


def tag(nome: str, texto: str, **atributos: str) -> str:
    attrs = "".join(f' {k}="{v}"' for k, v in atributos.items())
    return f"<{nome}{attrs}>\n{texto.strip()}\n</{nome}>"


@dataclass
class MontadorDeContexto:
    contador: Contador
    janela: int
    reserva_saida: int
    margem: float = 0.10
    instrucoes: str = INSTRUCOES
    turnos_recentes: int = 4
    max_trechos: int = 5
    relevancia_minima: float = 0.5    # fração da melhor nota

    @property
    def orcamento(self) -> int:
        util = int(self.janela * (1 - self.margem))
        return util - self.reserva_saida

    def montar(self, pergunta: str, *, regras: str,
               buscador: Buscador,
               historico: Sequence[Turno] = (),
               estado: str = "", memoria: str = "",
               resumidor: Resumidor = resumo_extrativo
               ) -> Contexto:
        sistema = (self.instrucoes + "\n\n"
                   + tag("regras_do_projeto", regras))
        final = tag("pergunta", pergunta)
        rel: list[Linha] = []
        livre = self.orcamento
        for nome, texto in (("instruções e regras", sistema),
                            ("pergunta", final)):
            rel.append(Linha(nome, self.contador.contar(texto),
                             "entrou"))
            livre -= rel[-1].tokens
        if livre < 0:
            raise OrcamentoEstourado(
                f"o obrigatório pede {self.orcamento - livre} "
                f"tokens e o orçamento é {self.orcamento}")

        def coube(nome: str, texto: str) -> bool:
            nonlocal livre
            t = self.contador.contar(texto)
            ok = t <= livre
            livre -= t if ok else 0
            rel.append(Linha(nome, t, "entrou" if ok else "fora"))
            return ok

        blocos: dict[str, str] = {}
        if estado and coube("estado da tarefa",
                            t := tag("estado_da_tarefa", estado)):
            blocos["estado"] = t

        antigos, recentes = dividir(historico,
                                    self.turnos_recentes)
        mantidos: list[Turno] = []
        pendentes = list(recentes)

        def estender(ate: int) -> None:
            """Puxa turnos do fim para o começo, sem pular."""
            while pendentes and len(mantidos) < ate:
                turno = pendentes[-1]
                if not coube(f"turno ({turno.papel})",
                             turno.texto):
                    pendentes.clear()
                    return
                mantidos.insert(0, pendentes.pop())

        estender(2)                     # a última troca primeiro

        consulta = pergunta + " " + " ".join(
            t.texto for t in mantidos[-2:] if t.papel == "user")
        achados = buscador.buscar(consulta)[:self.max_trechos]
        corte = achados[0][0] * self.relevancia_minima \
            if achados else 0
        docs = []
        for nota, trecho in achados:
            if nota < corte:
                break
            texto = tag("documento", trecho.texto,
                        fonte=trecho.fonte)
            if coube(f"doc {trecho.fonte}", texto):
                docs.append(texto)
            elif parcial := self._cortar(trecho.fonte,
                                         trecho.texto, livre):
                rel[-1] = Linha(f"doc {trecho.fonte}",
                                self.contador.contar(parcial),
                                "cortado")
                livre -= rel[-1].tokens
                docs.append(parcial)

        estender(self.turnos_recentes)
        if mantidos and mantidos[0].papel != "user":
            mantidos.pop(0)            # começa pelo usuário
            linha = next(x for x in reversed(rel)
                         if x.bloco == "turno (assistant)"
                         and x.situacao == "entrou")
            linha.situacao, livre = "fora", livre + linha.tokens
        antigos += recentes[:len(recentes) - len(mantidos)]

        if memoria and coube("memória",
                             t := tag("memoria", memoria)):
            blocos["memoria"] = t

        if antigos:
            t = tag("resumo_da_conversa", resumidor(antigos))
            if coube(f"resumo de {len(antigos)} turnos", t):
                rel[-1].situacao = "resumido"
                blocos["resumo"] = t

        partes = [blocos.get("memoria", ""),
                  blocos.get("resumo", ""), *reversed(docs),
                  blocos.get("estado", ""), final]
        usuario = "\n\n".join(p for p in partes if p)
        mensagens = [Mensagem("system", sistema)]
        mensagens += [Mensagem(t.papel, t.texto)
                      for t in mantidos]
        mensagens.append(Mensagem("user", usuario))
        return Contexto(mensagens, rel, self.orcamento)

    def _cortar(self, fonte: str, texto: str,
                livre: int) -> str:
        """Tira parágrafos do fim até caber; nunca corta frase."""
        paragrafos = texto.split("\n\n")
        while paragrafos:
            parcial = tag("documento", "\n\n".join(paragrafos)
                          + "\n\n[trecho cortado]", fonte=fonte)
            if self.contador.contar(parcial) <= livre:
                return parcial
            paragrafos.pop()
        return ""
