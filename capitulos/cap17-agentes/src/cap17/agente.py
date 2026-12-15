"""O ciclo do agente, sem framework.

A cada passo o código monta o contexto (instruções, notas do
agente e a conversa com os resultados antigos compactados), pede
o próximo passo ao modelo, confere os limites, executa as
ferramentas e grava uma linha de rastro por ação. Quem decide
quando parar é este código, não o modelo.
"""
import json
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path

from aurora_ia import (ChamadaDeFerramenta, Mensagem,
                       ResultadoDeFerramenta)
from pydantic import ValidationError

from .ferramentas import (DEFINICOES, FERRAMENTAS, Bancada,
                          ErroDaFerramenta, Final)

INSTRUCOES = (
    "Você é o agente de suporte técnico da Distribuidora "
    "Aurora e atende chamados da fila sistema. Investigue com "
    "as ferramentas antes de concluir; não invente causa, "
    "número nem procedimento. Anote o que descobrir, porque "
    "resultados antigos saem do contexto. Termine sempre com "
    "responder (dúvida resolvida pela documentação, citando "
    "as fontes) ou escalar (falha em produção ou dúvida que a "
    "documentação não resolve). Você não muda nada na "
    "produção.")
LEMBRETE = ("Termine com a ferramenta responder ou escalar; "
            "texto solto não encerra o chamado.")
OMITIDO = ("(resultado antigo omitido do contexto; o que "
           "importa deveria estar nas suas notas)")


@dataclass(frozen=True)
class Limites:
    max_passos: int = 8
    max_tokens: int = 20_000
    max_repeticoes: int = 2
    manter_resultados: int | None = 2   # None: não compacta


@dataclass
class Atendimento:
    chamado: str
    passos: int = 0
    tokens: int = 0
    chamadas: list[ChamadaDeFerramenta] = field(
        default_factory=list)
    final: Final | None = None
    parada: str = ""


def _instrucoes(bancada: Bancada) -> str:
    if not bancada.notas:
        return INSTRUCOES
    notas = "\n".join(f"- {n}" for n in bancada.notas)
    return f"{INSTRUCOES}\n\nSuas notas até agora:\n{notas}"


def compactar(mensagens: list[Mensagem],
              manter: int | None) -> list[Mensagem]:
    """Troca o conteúdo dos resultados mais antigos por um aviso.

    Os ids ficam, para a conversa continuar válida no provedor.
    """
    if manter is None:
        return mensagens
    com_resultado = [i for i, m in enumerate(mensagens)
                     if m.resultados]
    antigos = set(com_resultado[:-manter] if manter
                  else com_resultado)
    return [replace(m, resultados=tuple(
                replace(r, conteudo=OMITIDO)
                for r in m.resultados))
            if i in antigos else m
            for i, m in enumerate(mensagens)]


def _chave(c: ChamadaDeFerramenta) -> tuple[str, str]:
    try:
        args = json.dumps(json.loads(c.argumentos),
                          sort_keys=True, ensure_ascii=False)
    except json.JSONDecodeError:
        args = c.argumentos
    return c.nome, args


def _legivel(argumentos: str):
    try:
        return json.loads(argumentos)
    except json.JSONDecodeError:
        return argumentos


def executar(bancada: Bancada, c: ChamadaDeFerramenta,
             ) -> ResultadoDeFerramenta:
    registrada = FERRAMENTAS.get(c.nome)
    try:
        if registrada is None:
            raise ErroDaFerramenta(
                f"ferramenta desconhecida: {c.nome}")
        args = registrada.args.model_validate_json(c.argumentos)
        texto = registrada.funcao(bancada, args)
        return ResultadoDeFerramenta(c.id, texto)
    except ValidationError as e:
        erros = "; ".join(
            f"{'.'.join(map(str, x['loc'])) or 'raiz'}: "
            f"{x['msg']}" for x in e.errors())
        return ResultadoDeFerramenta(
            c.id, f"argumentos inválidos: {erros}", erro=True)
    except ErroDaFerramenta as e:
        return ResultadoDeFerramenta(c.id, str(e), erro=True)


class Rastro:
    """Uma linha JSON por ação; nada além do que o agente viu."""

    def __init__(self, arquivo: Path | None) -> None:
        self.arquivo = arquivo
        if arquivo:
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            arquivo.write_text("", encoding="utf-8")

    def __call__(self, **evento) -> None:
        if self.arquivo:
            with self.arquivo.open("a", encoding="utf-8") as f:
                f.write(json.dumps(evento, ensure_ascii=False)
                        + "\n")


def atender(chamado: str, provedor, modelo: str,
            bancada: Bancada, limites: Limites = Limites(),
            rastro: Rastro = Rastro(None)) -> Atendimento:
    at = Atendimento(chamado)
    conversa = [Mensagem("user", chamado)]
    repeticoes: Counter = Counter()

    def parar(motivo: str) -> Atendimento:
        at.parada = motivo
        rastro(fim=motivo, passos=at.passos, tokens=at.tokens)
        return at

    while True:
        if at.passos >= limites.max_passos:
            return parar("limite de passos")
        if at.tokens >= limites.max_tokens:
            return parar("orçamento de tokens")
        at.passos += 1
        contexto = [Mensagem("system", _instrucoes(bancada)),
                    *compactar(conversa,
                               limites.manter_resultados)]
        r = provedor.gerar(contexto, modelo=modelo,
                           max_tokens=800, ferramentas=DEFINICOES)
        at.tokens += r.tokens_entrada + r.tokens_saida
        conversa.append(r.como_mensagem())
        if not r.chamadas:
            rastro(passo=at.passos, texto_solto=r.texto[:300],
                   tokens=at.tokens)
            conversa.append(Mensagem("user", LEMBRETE))
            continue
        resultados = []
        for c in r.chamadas:
            repeticoes[_chave(c)] += 1
            if repeticoes[_chave(c)] > limites.max_repeticoes:
                return parar(f"chamada repetida: {c.nome}")
            res = executar(bancada, c)
            at.chamadas.append(c)
            rastro(passo=at.passos, ferramenta=c.nome,
                   argumentos=_legivel(c.argumentos),
                   erro=res.erro, resultado=res.conteudo[:300],
                   tokens=at.tokens)
            resultados.append(res)
        conversa.append(
            Mensagem("user", "", resultados=tuple(resultados)))
        if bancada.final:
            at.final = bancada.final
            return parar(at.final.tipo)
