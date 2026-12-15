"""Os roteiros escritos à mão do capítulo 17, no formato de
cada framework.

Os mesmos passos dirigem as três versões do agente, para que a
comparação seja do código em volta, não do modelo.
"""
import json

from cap17.roteiros import ROTEIROS
from pydantic_ai.messages import (ModelMessage, ModelResponse,
                                  TextPart, ToolCallPart)
from pydantic_ai.models.function import AgentInfo, FunctionModel


def passos(nome: str) -> list[list[tuple]]:
    """Cada passo: lista de chamadas (nome, argumentos, id)."""
    return [[(c.nome, json.loads(c.argumentos), c.id)
             for c in r.chamadas] for r in ROTEIROS[nome]]


def modelo_pydantic_ai(nome: str) -> FunctionModel:
    fila = passos(nome)

    def responder(mensagens: list[ModelMessage],
                  info: AgentInfo) -> ModelResponse:
        if not fila:
            return ModelResponse(parts=[TextPart("fim")])
        return ModelResponse(parts=[
            ToolCallPart(n, a, tool_call_id=i)
            for n, a, i in fila.pop(0)])
    return FunctionModel(responder, model_name="roteiro")
