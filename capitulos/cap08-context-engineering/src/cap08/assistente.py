"""O assistente: monta o contexto e chama o modelo."""
from aurora_ia import ProvedorLLM, Resposta

from .montador import Contexto, MontadorDeContexto


def responder(provedor: ProvedorLLM, modelo: str,
              montador: MontadorDeContexto, pergunta: str,
              **partes) -> tuple[Resposta, Contexto]:
    ctx = montador.montar(pergunta, **partes)
    resposta = provedor.gerar(ctx.mensagens, modelo=modelo,
                              max_tokens=montador.reserva_saida)
    return resposta, ctx
