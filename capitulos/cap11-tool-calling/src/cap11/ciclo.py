"""O ciclo de ferramentas.

O modelo só pede. Este código confere o nome, valida os
argumentos, aplica a permissão do usuário, executa (ou manda para
aprovação), registra tudo e devolve o resultado ao modelo. O
ciclo tem um limite de passos, para não rodar sem fim.
"""
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

from aurora_ia import (ChamadaDeFerramenta, Mensagem,
                       ResultadoDeFerramenta, Resposta)
from pydantic import ValidationError

from . import aprovacoes
from .ferramentas import (FERRAMENTAS, SemPermissao,
                          validar_pedido)
from .usuarios import Usuario

INSTRUCOES = (
    "Você é o assistente comercial da Distribuidora Aurora. "
    "Responda em português, curto. Use as ferramentas para "
    "consultar dados; não invente preço, estoque nem cliente. "
    "Pedidos só são criados depois da aprovação de um gerente: "
    "nunca diga que um pedido foi criado se a ferramenta disse "
    "que ele está aguardando aprovação. Se uma ferramenta "
    "devolver erro, explique ao usuário em vez de insistir.")


@dataclass
class Conversa:
    resposta: str
    passos: int
    chamadas: list[ChamadaDeFerramenta] = field(
        default_factory=list)
    interrompida: bool = False


def executar(erp, quem: Usuario, chamada: ChamadaDeFerramenta,
             ) -> ResultadoDeFerramenta:
    registrada = FERRAMENTAS.get(chamada.nome)
    try:
        if registrada is None:
            raise SemPermissao(
                f"ferramenta desconhecida: {chamada.nome}")
        args = registrada.args.model_validate_json(
            chamada.argumentos)
        if registrada.escrita:
            validar_pedido(erp, quem, args)
            numero = aprovacoes.registrar(erp, quem, args)
            texto = json.dumps({
                "situacao": "aguardando aprovação",
                "aprovacao": numero,
                "aviso": "o pedido ainda NÃO foi criado"},
                ensure_ascii=False)
        else:
            texto = registrada.funcao(erp, quem, args)
        resultado = ResultadoDeFerramenta(chamada.id, texto)
    except ValidationError as e:
        erros = "; ".join(
            f"{'.'.join(map(str, x['loc'])) or 'raiz'}: "
            f"{x['msg']}" for x in e.errors())
        resultado = ResultadoDeFerramenta(
            chamada.id, f"argumentos inválidos: {erros}",
            erro=True)
    except SemPermissao as e:
        resultado = ResultadoDeFerramenta(
            chamada.id, str(e), erro=True)
    _auditar(erp, quem, chamada, resultado)
    return resultado


def _auditar(erp, quem, chamada, resultado) -> None:
    erp.execute(
        "INSERT INTO auditoria (instante, usuario, ferramenta,"
        " argumentos, erro, resultado) VALUES (?,?,?,?,?,?)",
        (datetime.now(timezone.utc).isoformat(), quem.login,
         chamada.nome, chamada.argumentos, int(resultado.erro),
         resultado.conteudo[:2000]))
    erp.commit()


def conversar(pergunta: str, quem: Usuario, provedor, modelo,
              erp, max_passos: int = 6,
              max_tokens: int = 800) -> Conversa:
    definicoes = [r.definicao for r in FERRAMENTAS.values()]
    mensagens = [Mensagem("system", INSTRUCOES),
                 Mensagem("user", pergunta)]
    feitas: list[ChamadaDeFerramenta] = []
    for passo in range(1, max_passos + 1):
        r: Resposta = provedor.gerar(
            mensagens, modelo=modelo, max_tokens=max_tokens,
            ferramentas=definicoes)
        if not r.chamadas:
            return Conversa(r.texto, passo, feitas)
        mensagens.append(r.como_mensagem())
        resultados = [executar(erp, quem, c)
                      for c in r.chamadas]
        feitas.extend(r.chamadas)
        mensagens.append(
            Mensagem("user", "", resultados=tuple(resultados)))
    return Conversa(
        "Parei: a conversa passou do limite de passos.",
        max_passos, feitas, interrompida=True)
