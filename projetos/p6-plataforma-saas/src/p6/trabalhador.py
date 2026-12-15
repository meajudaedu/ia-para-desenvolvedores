"""O trabalhador: pega um trabalho da fila e faz.

No container ele roda numa thread do próprio serviço (cada
réplica tem o seu); com duas réplicas, são dois trabalhadores na
mesma fila, e o SKIP LOCKED garante que nenhum trabalho sai duas
vezes. Erro transitório volta para a fila; na terceira, desiste.
"""
import logging
import threading

from aurora_ia import ErroTransitorio

from . import fila

LOG = logging.getLogger("p6.trabalhador")


def um_passo(plataforma) -> fila.Trabalho | None:
    t = fila.pegar(plataforma.banco)
    if t is None:
        return None
    try:
        if t.tipo != "rascunhar":
            raise ValueError(f"tipo desconhecido: {t.tipo}")
        situacao = plataforma.atendimento.rascunhar(t.empresa,
                                                    t.chamado_id)
    except ErroTransitorio as e:
        destino = fila.falhar(plataforma.banco, t, str(e))
        LOG.warning("trabalho %s: %s (%s)", t.id, e, destino)
    except Exception as e:
        # Erro que se repete não melhora tentando: desiste já.
        fila.falhar(plataforma.banco, fila.Trabalho(
            t.id, t.empresa, t.tipo, t.chamado_id,
            fila.TENTATIVAS), repr(e))
        LOG.exception("trabalho %s desistiu", t.id)
    else:
        fila.concluir(plataforma.banco, t)
        LOG.info("trabalho %s da %s: %s", t.id, t.empresa,
                 situacao)
    return t


def esvaziar(plataforma) -> int:
    """Roda até a fila acabar (testes, avaliação, simulação)."""
    n = 0
    while um_passo(plataforma):
        n += 1
    return n


def em_segundo_plano(plataforma, pausa: float = 1.0
                     ) -> threading.Event:
    parar = threading.Event()

    def laco():
        while not parar.is_set():
            try:
                if um_passo(plataforma) is None:
                    parar.wait(pausa)
            except Exception:
                LOG.exception("falha no trabalhador")
                parar.wait(pausa)
    threading.Thread(target=laco, name="trabalhador",
                     daemon=True).start()
    return parar
