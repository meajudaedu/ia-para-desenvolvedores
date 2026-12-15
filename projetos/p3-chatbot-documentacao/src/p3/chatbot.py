"""O chatbot: reescreve, busca, confere o acesso, responde, cita.

Uma pergunta passa por cinco portas antes de virar resposta, e
cada saída fica registrada no turno:
  bloqueado_acesso   um pedaço restrito chegou à montagem
  abaixo_do_limiar   nada parecido no manual; nem chama o modelo
  modelo_sem_base    o modelo disse que as fontes não bastam
  sem_citacao_valida a resposta não cita fonte que veio
  respondida         passou por todas
"""
from dataclasses import dataclass, field

from aurora_ia import Mensagem
from cap07.biblioteca import Prompt, renderizar
from cap14.assistente import (NAO_ENCONTREI, SINAL, citacoes,
                              montar_contexto)
from cap14.recuperacao import Recuperado

from . import banco
from .acesso import AcessoNegado, Usuario, conferir
from .busca import buscar

# Calibrado com o conjunto dourado e o embedder simulado
# (p3.avaliar --calibrar). Com um embedder de verdade, calibre de
# novo: as notas mudam de escala.
LIMIAR = 0.20


@dataclass(frozen=True)
class Turno:
    conversa: int
    turno: int
    texto: str
    situacao: str
    pergunta_usada: str
    fontes: list[str] = field(default_factory=list)
    recuperados: list[Recuperado] = field(default_factory=list)


class Chatbot:
    def __init__(self, con, indice, embedder, provedor,
                 condensar: Prompt, responder: Prompt,
                 modelo: str, modelo_condensar: str | None = None,
                 limiar: float = LIMIAR, k: int = 4,
                 buscar_fn=buscar) -> None:
        self.con, self.indice = con, indice
        self.embedder, self.provedor = embedder, provedor
        self.condensar, self.responder = condensar, responder
        self.modelo = modelo
        self.modelo_condensar = modelo_condensar or modelo
        self.limiar, self.k = limiar, k
        self.buscar_fn = buscar_fn

    def perguntar(self, usuario: Usuario, pergunta: str,
                  conversa: int | None = None) -> Turno:
        if conversa is None:
            conversa = banco.nova_conversa(
                self.con, usuario.login, usuario.perfil)
        uso = {"tokens_entrada": 0, "tokens_saida": 0,
               "chamadas": 0}
        usada = self._completar(conversa, pergunta, uso)
        achados = self.buscar_fn(self.indice, self.embedder,
                                 usada, usuario.perfil, self.k)
        texto, situacao, fontes = self._responder(
            usuario, usada, achados, uso)
        turno = banco.registrar(
            self.con, conversa, pergunta=pergunta,
            pergunta_usada=usada, resposta=texto,
            situacao=situacao, fontes=fontes,
            pedacos=[a.pedaco.id for a in achados],
            nota=max((a.nota for a in achados), default=0.0),
            modelo=self.modelo, prompts=self._versoes(), **uso)
        return Turno(conversa, turno, texto, situacao, usada,
                     fontes, achados)

    def _chamar(self, mensagens: list[Mensagem], modelo: str,
                max_tokens: int, uso: dict) -> str:
        r = self.provedor.gerar(mensagens, modelo=modelo,
                                max_tokens=max_tokens)
        uso["tokens_entrada"] += r.tokens_entrada
        uso["tokens_saida"] += r.tokens_saida
        uso["chamadas"] += 1
        return r.texto.strip()

    def _completar(self, conversa: int, pergunta: str,
                   uso: dict) -> str:
        anteriores = banco.historico(self.con, conversa)
        if not anteriores:
            return pergunta     # primeira pergunta: nada a fazer
        mensagens = renderizar(
            self.condensar,
            historico="\n".join(f"- {p}" for p in anteriores),
            pergunta=pergunta)
        texto = self._chamar(mensagens, self.modelo_condensar,
                             self.condensar.max_tokens, uso)
        # Reescrita vazia ou em várias linhas: fica a original.
        return texto if texto and "\n" not in texto else pergunta

    def _responder(self, usuario, pergunta, achados, uso):
        try:
            conferir([a.pedaco for a in achados], usuario.perfil)
        except AcessoNegado:
            return NAO_ENCONTREI, "bloqueado_acesso", []
        melhor = max((a.nota for a in achados), default=0.0)
        if melhor < self.limiar:
            return NAO_ENCONTREI, "abaixo_do_limiar", []
        mensagens = renderizar(
            self.responder, contexto=montar_contexto(achados),
            pergunta=pergunta)
        texto = self._chamar(mensagens, self.modelo,
                             self.responder.max_tokens, uso)
        if SINAL in texto:
            return NAO_ENCONTREI, "modelo_sem_base", []
        usadas = citacoes(texto)
        if not usadas or not usadas <= set(
                range(1, len(achados) + 1)):
            return NAO_ENCONTREI, "sem_citacao_valida", []
        fontes = []
        for n in sorted(usadas):
            p = achados[n - 1].pedaco
            fontes.append(f"[{n}] {p.documento} > {p.secoes[0]}"
                          f" (revisado em {p.atualizado})")
        return texto, "respondida", fontes

    def _versoes(self) -> str:
        return ", ".join(f"{p.nome} v{p.versao} {p.sha256[:12]}"
                         for p in (self.condensar,
                                   self.responder))
