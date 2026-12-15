from datetime import date
from decimal import Decimal
from pathlib import Path

from cap24.precos import carregar
from cap26 import conferir, custo

RAIZ = Path(__file__).resolve().parents[1]
EXEMPLO = RAIZ / "exemplo"
HOJE = date(2026, 12, 15)


def ler(nome: str) -> str:
    return (EXEMPLO / nome).read_text(encoding="utf-8")


def test_proposta_do_exemplo_aprovada():
    rel = conferir.conferir_proposta(ler("ipe/proposta.md"), HOJE)
    assert rel.aprovado, rel.problemas


def test_proposta_ruim_reprovada_pelos_motivos_certos():
    rel = conferir.conferir_proposta(
        ler("ipe/proposta-ruim.md"), HOJE)
    texto = "\n".join(rel.problemas)
    assert not rel.aprovado
    assert "falta a seção 'Alternativas sem IA'" in texto
    assert "Consultado em" in texto
    assert "Riscos: linha 1 sem 'Mitigação'" in texto
    assert "Riscos: linha 2 sem 'Responsável'" in texto
    assert "Indicadores: linha 1 sem 'Linha de base'" in texto
    assert "Dias 1 a 30: falta Critério" in texto
    assert "Dias 31 a 60: falta Entrega, Critério" in texto
    assert "Fora do escopo: nenhum item" in texto
    for promessa in ("100%", "zero erros", "revolucionário"):
        assert promessa in texto


def test_precos_vencidos_reprovam():
    depois = date(2027, 4, 1)
    rel = conferir.conferir_proposta(ler("ipe/proposta.md"),
                                     depois)
    assert any("dias atrás" in p for p in rel.problemas)


def test_plano_do_lucas_aprovado():
    rel = conferir.conferir_plano(ler("plano-lucas.md"))
    assert rel.aprovado, rel.problemas


def test_modelos_vazios_nao_passam():
    for nome, tipo in (("proposta.md", "proposta"),
                       ("plano-30-60-90.md", "plano")):
        texto = (RAIZ / "modelos" / nome).read_text("utf-8")
        if tipo == "proposta":
            rel = conferir.conferir_proposta(texto, HOJE)
        else:
            rel = conferir.conferir_plano(texto)
        assert not rel.aprovado


def test_tabela_le_colunas():
    corpo = "| A | B |\n| --- | --- |\n| 1 | |\n"
    assert conferir.tabela(corpo) == [{"A": "1", "B": ""}]


def test_custo_bate_com_a_conta_do_capitulo_24():
    vol = custo.ler(EXEMPLO / "ipe" / "volumes.toml")
    tabela = carregar()
    valor = custo.mensal(tabela, vol, "claude-sonnet-5-5")
    # 1050 x 2,00 + 85 x 10,00 por milhão = US$ 0,00295 por
    # documento; x 66 x 22 x 1,10
    esperado = Decimal("0.00295") * 66 * 22 * Decimal("1.10")
    assert valor == esperado
    assert custo.centavos(valor) == Decimal("4.71")


def test_custo_da_proposta_igual_ao_calculado():
    vol = custo.ler(EXEMPLO / "ipe" / "volumes.toml")
    tabela = carregar()
    texto = ler("ipe/proposta.md")
    for modelo in vol.modelos:
        valor = custo.centavos(custo.mensal(tabela, vol, modelo))
        reais = str(valor).replace(".", ",")
        linha = f"| {modelo} | US$ {reais} |"
        assert linha in texto, linha
