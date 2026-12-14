import pytest
from aurora_ia import ProvedorSimulado

from cap08.assistente import responder
from cap08.documentos import Buscador, Trecho, carregar_trechos
from cap08.historico import Turno, dividir, resumidor_com_modelo
from cap08.montador import MontadorDeContexto, OrcamentoEstourado
from cap08.montar import exemplo

PERGUNTA = ("Como fica a comissão de um representante que "
            "vendeu R$ 130.000,00 com meta de R$ 100.000,00, se "
            "o cliente pagou com 40 dias de atraso?")


class PorPalavra:
    """Contador previsível: uma palavra, um token."""

    def contar(self, texto: str) -> int:
        return len(texto.split())


def montar(janela, pergunta=PERGUNTA, **mudancas):
    d = exemplo()
    partes = dict(regras=d["regras"],
                  buscador=Buscador(carregar_trechos()),
                  historico=d["historico"], estado=d["estado"],
                  memoria=d["memoria"])
    partes.update(mudancas)
    m = MontadorDeContexto(PorPalavra(), janela,
                           reserva_saida=200)
    return m.montar(pergunta, **partes)


def situacao(ctx, inicio):
    return [x.situacao for x in ctx.relatorio
            if x.bloco.startswith(inicio)]


def test_orcamento_desconta_saida_e_margem():
    m = MontadorDeContexto(PorPalavra(), 1000, reserva_saida=200)
    assert m.orcamento == 700


def test_obrigatorio_que_nao_cabe_e_erro_e_nao_corte():
    with pytest.raises(OrcamentoEstourado, match="obrigatório"):
        montar(400)


def test_regras_no_sistema_e_pergunta_no_fim():
    ctx = montar(2000)
    sistema, *_, ultima = ctx.mensagens
    assert sistema.papel == "system"
    assert "<regras_do_projeto>" in sistema.conteudo
    assert ultima.conteudo.endswith(
        f"<pergunta>\n{PERGUNTA}\n</pergunta>")


def test_busca_acha_as_secoes_de_comissao():
    achados = Buscador(carregar_trechos()).buscar(PERGUNTA)
    fontes = [t.fonte for _, t in achados[:2]]
    assert fontes == [
        "comissao.md#Atraso no pagamento do cliente",
        "comissao.md#Representante"]


def test_trecho_mais_relevante_fica_junto_da_pergunta():
    texto = montar(2000).mensagens[-1].conteudo
    assert texto.index("#Representante") < texto.index("#Atraso")
    assert "frete.md" not in texto       # abaixo da relevância


def test_com_janela_grande_tudo_entra():
    ctx = montar(2000)
    assert "fora" not in [x.situacao for x in ctx.relatorio]
    assert situacao(ctx, "resumo") == ["resumido"]


def test_com_janela_curta_saem_memoria_e_resumo_antes():
    ctx = montar(600)
    assert situacao(ctx, "doc comissao.md#Atraso") == ["entrou"]
    assert situacao(ctx, "memória") == ["fora"]
    assert situacao(ctx, "resumo") == ["fora"]
    assert ctx.mensagens[1].papel == "user"


@pytest.mark.parametrize("janela", [500, 600, 650, 900, 2000])
def test_nunca_passa_do_orcamento(janela):
    ctx = montar(janela)
    assert ctx.usados <= ctx.orcamento


def test_recentes_sempre_comecam_pelo_usuario():
    h = [Turno("user", "a"), Turno("assistant", "b"),
         Turno("user", "c"), Turno("assistant", "d")]
    assert dividir(h, 3) == (h[:2], h[2:])
    assert dividir(h, 4) == ([], h)
    assert dividir(h, 0) == (h, [])


def test_turnos_antigos_vao_para_o_resumidor():
    recebidos = []

    def resumidor(turnos):
        recebidos.extend(turnos)
        return "resumo"

    ctx = montar(2000, resumidor=resumidor)
    assert len(recebidos) == 6
    assert "<resumo_da_conversa>\nresumo\n" in (
        ctx.mensagens[-1].conteudo)


def test_documento_longo_e_cortado_entre_paragrafos():
    longo = Trecho("manual.md#Comissão",
                   "Primeiro parágrafo sobre comissão.\n\n"
                   + "comissão " * 600)
    ctx = montar(1000, buscador=Buscador([longo]), memoria="",
                 historico=[])
    texto = ctx.mensagens[-1].conteudo
    assert situacao(ctx, "doc manual") == ["cortado"]
    assert ("Primeiro parágrafo sobre comissão.\n\n"
            "[trecho cortado]") in texto


def test_resumidor_com_modelo_manda_a_conversa():
    provedor = ProvedorSimulado(["- decidiu usar Decimal"])
    resumir = resumidor_com_modelo(provedor, "simulado-1")
    texto = resumir([Turno("user", "float ou Decimal?"),
                     Turno("assistant", "Decimal.")])
    assert texto == "- decidiu usar Decimal"
    enviado = provedor.chamadas[0][1].conteudo
    assert "user: float ou Decimal?" in enviado


def test_responder_reserva_a_saida_como_max_tokens():
    provedor = ProvedorSimulado(["R$ 3.500,00"])
    d = exemplo()
    m = MontadorDeContexto(PorPalavra(), 2000, reserva_saida=300)
    r, ctx = responder(provedor, "simulado-1", m, PERGUNTA,
                       regras=d["regras"],
                       buscador=Buscador(carregar_trechos()))
    assert r.texto == "R$ 3.500,00"
    assert provedor.chamadas[0] == ctx.mensagens
