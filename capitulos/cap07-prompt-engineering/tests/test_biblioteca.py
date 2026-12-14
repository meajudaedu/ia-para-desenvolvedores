import shutil
from pathlib import Path

import pytest

from cap07 import trava
from cap07.biblioteca import (PASTA, ErroDePrompt, carregar,
                              renderizar, versoes)
from cap07.mostrar import texto_renderizado

INSTANTANEOS = Path(__file__).parent / "instantaneos"

PROMPT_MINIMO = """nome: teste
versao: 1
descricao: x
variaveis: [nome]
sistema: Responda em uma frase.
usuario: {usuario}
"""


def escrever(pasta, usuario):
    (pasta / "teste").mkdir(parents=True, exist_ok=True)
    (pasta / "teste" / "v1.yaml").write_text(
        PROMPT_MINIMO.format(usuario=usuario), encoding="utf-8")


def test_sem_versao_carrega_a_mais_recente():
    assert versoes("revisar-diff") == [1, 2]
    assert carregar("revisar-diff").versao == 2
    assert carregar("revisar-diff", 1).versao == 1


def test_variavel_faltando_ou_sobrando_e_recusada():
    p = carregar("planejar-tarefa")
    with pytest.raises(ErroDePrompt, match="faltam"):
        renderizar(p, tarefa="x")
    with pytest.raises(ErroDePrompt, match="sobram"):
        renderizar(p, tarefa="x", contexto="y", extra="z")


def test_texto_e_variaveis_declaradas_precisam_bater(tmp_path):
    escrever(tmp_path, "Olá, $nome. Pedido $pedido.")
    with pytest.raises(ErroDePrompt, match="declara"):
        carregar("teste", pasta=tmp_path)


def test_cifrao_solto_e_recusado(tmp_path):
    escrever(tmp_path, '"Custa R$ 10, $nome."')
    with pytest.raises(ErroDePrompt, match="cifrão"):
        carregar("teste", pasta=tmp_path)
    escrever(tmp_path, '"Custa R$$ 10, $nome."')
    prompt = carregar("teste", pasta=tmp_path)
    msgs = renderizar(prompt, nome="Ana")
    assert msgs[1].conteudo == "Custa R$ 10, Ana."


def test_valor_com_cifrao_e_chaves_entra_intacto():
    chamado = 'cobraram R$ 87,00 a mais {"pedido": 1}'
    msgs = renderizar(carregar("classificar-chamado"),
                      chamado=chamado)
    assert chamado in msgs[1].conteudo


def test_exemplos_vao_para_o_sistema_e_o_caso_para_o_usuario():
    sistema, usuario = renderizar(carregar("classificar-chamado"),
                                  chamado="Esqueci a senha")
    assert sistema.papel == "system" and usuario.papel == "user"
    assert sistema.conteudo.count("<exemplo>") == 4
    assert '<contraexemplo motivo="explica' in sistema.conteudo
    assert "Esqueci a senha" not in sistema.conteudo


def test_trava_em_dia():
    assert trava.conferir() == []


def test_trava_recusa_edicao_de_versao_publicada(tmp_path):
    copia = tmp_path / "prompts"
    shutil.copytree(PASTA, copia)
    arquivo = copia / "revisar-diff" / "v2.yaml"
    arquivo.write_text(arquivo.read_text(encoding="utf-8")
                       + "# ajuste\n", encoding="utf-8")
    assert trava.conferir(copia) == [
        "revisar-diff/v2.yaml: editado depois de publicado"]
    with pytest.raises(SystemExit, match="recusado"):
        trava.incluir(copia)


def test_versao_nova_precisa_entrar_na_trava(tmp_path):
    copia = tmp_path / "prompts"
    shutil.copytree(PASTA, copia)
    v3 = (copia / "revisar-diff" / "v2.yaml").read_text(
        encoding="utf-8").replace("versao: 2", "versao: 3")
    (copia / "revisar-diff" / "v3.yaml").write_text(
        v3, encoding="utf-8")
    assert trava.conferir(copia) == [
        "revisar-diff/v3.yaml: versão nova fora da trava"]
    assert trava.incluir(copia) == ["revisar-diff/v3.yaml"]
    assert trava.conferir(copia) == []


@pytest.mark.parametrize("nome, caso", [
    ("classificar-chamado", "pedido-incompleto"),
    ("revisar-diff", "sql-com-fstring")])
def test_prompt_renderizado_igual_ao_instantaneo(nome, caso):
    esperado = INSTANTANEOS / f"{nome}--{caso}.txt"
    assert texto_renderizado(nome, caso) == esperado.read_text(
        encoding="utf-8"), (
        "o texto mudou; se foi de propósito, regenere com "
        f"python -m cap07.mostrar {nome} {caso} > {esperado}")
