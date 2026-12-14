import random

from aurora_ia import ErroPermanente, Resposta
from cap03.bancada import configuracoes, medir_variacao, rodar

ASSUNTOS = ["Seu boleto vence amanhã", "Lembrete: boleto do pedido 10459 vence amanhã",
            "Aviso de vencimento do boleto", "Atenção: vencimento amanhã"]


class ProvedorDeTeste:
    """Imita um modelo: com temperatura 0 repete a mesma resposta; com mais temperatura, varia."""

    nome = "teste"

    def __init__(self, aceita_temperatura: bool = True):
        self.aceita = aceita_temperatura
        self.sorteio = random.Random(1)

    def gerar(self, mensagens, *, modelo, max_tokens=1024, temperatura=None, esforco=None):
        if temperatura is not None and not self.aceita:
            raise ErroPermanente("parâmetro temperature não suportado por este modelo")
        if not temperatura:
            texto = ASSUNTOS[0]
        else:
            texto = self.sorteio.choice(ASSUNTOS[: 1 + int(temperatura * 3)])
        return Resposta(texto, modelo, tokens_entrada=40, tokens_saida=len(texto.split()))


def test_respostas_iguais_tem_semelhanca_maxima():
    assert medir_variacao(["a", "a", "a"]) == (1, 1.0)


def test_respostas_diferentes_baixam_a_semelhanca():
    distintas, semelhanca = medir_variacao(["Seu boleto vence amanhã", "Aviso de vencimento"])
    assert distintas == 2 and semelhanca < 0.7


def test_temperatura_zero_repete_e_temperatura_alta_varia():
    p = ProvedorDeTeste()
    fria = rodar(p, "m", "t0", {"temperatura": 0.0}, 8, 50)
    quente = rodar(p, "m", "t1", {"temperatura": 1.0}, 8, 50)
    assert fria.respostas_distintas == 1
    assert quente.respostas_distintas > 1 and quente.semelhanca_media < fria.semelhanca_media


def test_parametro_recusado_vira_aviso_e_nao_derruba_a_bancada():
    resultado = rodar(ProvedorDeTeste(aceita_temperatura=False), "m", "temperatura 0.5", {"temperatura": 0.5}, 3, 50)
    assert isinstance(resultado, str) and "recusado" in resultado


def test_configuracoes_combinam_temperaturas_e_esforcos():
    nomes = [n for n, _ in configuracoes("0,1", "low,high")]
    assert nomes == ["padrão do provedor", "temperatura 0", "temperatura 1", "esforço low", "esforço high"]
