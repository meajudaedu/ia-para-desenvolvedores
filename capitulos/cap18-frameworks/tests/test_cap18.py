import json
import os

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")

import pytest  # noqa: E402
from cap17 import ferramentas as f  # noqa: E402
from cap17.agente import atender  # noqa: E402
from cap17.ferramentas import bancada_padrao  # noqa: E402
from cap17.roteiros import (CHAMADOS,  # noqa: E402
                            provedor_de_roteiro)
from langgraph.checkpoint.sqlite import SqliteSaver  # noqa: E402
from langgraph.types import Command  # noqa: E402
from pydantic_ai import UsageLimits  # noqa: E402
from pydantic_ai.exceptions import (  # noqa: E402
    UsageLimitExceeded)
from pydantic_ai.messages import (ModelResponse,  # noqa: E402
                                  ToolCallPart)
from pydantic_ai.models.function import (  # noqa: E402
    FunctionModel)

from cap18.com_langgraph import (SERDE, criar_grafo,  # noqa: E402
                                 inicio)
from cap18.com_pydantic_ai import (LIMITES,  # noqa: E402
                                   Repeticao, criar_agente)
from cap18.roteiro import modelo_pydantic_ai  # noqa: E402

FONTE = "erros-da-api.md#ERR-CRED-403"


def _pydantic(nome, limites=LIMITES, rastro=None):
    return criar_agente(rastro).run_sync(
        CHAMADOS[nome], model=modelo_pydantic_ai(nome),
        deps=bancada_padrao(), usage_limits=limites)


def _grafo(nome, checkpointer=None):
    g = criar_grafo(bancada_padrao(), provedor_de_roteiro(nome),
                    "roteiro", checkpointer=checkpointer)
    cfg = {"configurable": {"thread_id": nome}}
    return g, cfg, g.invoke(inicio(CHAMADOS[nome]), cfg)


def test_pydantic_ai_credito_responde_com_fonte():
    r = _pydantic("credito")
    assert isinstance(r.output, f.Responder)
    assert r.output.fontes == [FONTE]


def test_pydantic_ai_email_escala():
    r = _pydantic("email")
    assert isinstance(r.output, f.Escalar)
    assert r.output.severidade == "SEV2"
    assert r.usage.tool_calls == 6


def test_pydantic_ai_para_na_repeticao():
    with pytest.raises(Repeticao, match="consultar_servico"):
        _pydantic("portal")


def test_pydantic_ai_respeita_limite_de_requisicoes():
    with pytest.raises(UsageLimitExceeded):
        _pydantic("email", UsageLimits(request_limit=3))


def test_pydantic_ai_recusa_fonte_nao_consultada():
    fila = [
        [("responder", {"texto": "É bloqueio de crédito.",
                        "fontes": [FONTE]})],
        [("buscar_documentacao", {"consulta": "ERR-CRED-403"})],
        [("responder", {"texto": "É bloqueio de crédito.",
                        "fontes": [FONTE]})],
    ]
    vistos = []

    def modelo(mensagens, info):
        vistos.append(mensagens[-1])
        return ModelResponse(parts=[
            ToolCallPart(n, a, tool_call_id=f"c{len(vistos)}")
            for n, a in fila.pop(0)])

    r = criar_agente().run_sync(
        CHAMADOS["credito"], model=FunctionModel(modelo),
        deps=bancada_padrao())
    assert r.output.fontes == [FONTE]
    assert "fonte não consultada" in str(vistos[1])


def test_pydantic_ai_grava_rastro(tmp_path):
    arq = tmp_path / "email.jsonl"
    _pydantic("email", rastro=arq)
    linhas = [json.loads(x) for x in
              arq.read_text(encoding="utf-8").splitlines()]
    assert [x["ferramenta"] for x in linhas][:2] == [
        "consultar_servico", "buscar_logs"]


@pytest.mark.parametrize("nome", sorted(CHAMADOS))
def test_langgraph_chega_ao_mesmo_desfecho(nome):
    sem = atender(CHAMADOS[nome], provedor_de_roteiro(nome),
                  "roteiro", bancada_padrao())
    _, _, fim = _grafo(nome)
    assert (fim["parada"], fim["passos"], fim["tokens"]) == (
        sem.parada, sem.passos, sem.tokens)


def test_langgraph_pausa_e_retoma_a_aprovacao():
    g, cfg, fim = _grafo("credito")
    assert fim["__interrupt__"][0].value["fontes"] == [FONTE]
    assert g.get_state(cfg).next == ("aprovar",)
    fim = g.invoke(Command(resume="aprovada"), cfg)
    assert fim["decisao"] == "aprovada"
    assert g.get_state(cfg).next == ()


def test_langgraph_retoma_em_outra_conexao(tmp_path):
    banco = str(tmp_path / "cp.sqlite")
    with SqliteSaver.from_conn_string(banco) as cp:
        cp.serde = SERDE
        _grafo("credito", cp)
    with SqliteSaver.from_conn_string(banco) as cp:
        cp.serde = SERDE
        g = criar_grafo(bancada_padrao(), None, "-",
                        checkpointer=cp)
        cfg = {"configurable": {"thread_id": "credito"}}
        assert g.get_state(cfg).values["passos"] == 2
        fim = g.invoke(Command(resume="ok"), cfg)
    assert fim["decisao"] == "ok"


def test_langgraph_escala_sem_pedir_aprovacao():
    _, _, fim = _grafo("email")
    assert fim["parada"] == "escalado"
    assert "__interrupt__" not in fim
    assert fim["proposta"]["severidade"] == "SEV2"
