"""Ajusta um JSON Schema para o modo estrito dos provedores (capítulo 10).

No modo estrito, OpenAI e Anthropic exigem que todo objeto declare
additionalProperties: false e liste todas as propriedades em required.
Campo opcional vira tipo que aceita null. Algumas restrições (mínimo,
máximo, tamanho) não são garantidas pela geração; quem garante é a
validação da aplicação depois que a resposta chega.
"""
import copy
from typing import Any

RESTRICOES_NAO_GARANTIDAS = ("minimum", "maximum", "exclusiveMinimum",
                             "exclusiveMaximum", "minLength", "maxLength",
                             "minItems", "maxItems", "pattern", "format")


def estrito(esquema: dict[str, Any]) -> dict[str, Any]:
    """Devolve uma cópia do esquema pronta para o modo estrito."""
    novo = copy.deepcopy(esquema)
    _ajustar(novo)
    return novo


def _ajustar(no: Any) -> None:
    if isinstance(no, list):
        for item in no:
            _ajustar(item)
        return
    if not isinstance(no, dict):
        return
    no.pop("title", None)
    no.pop("default", None)
    removidas = [r for r in RESTRICOES_NAO_GARANTIDAS if r in no]
    for r in removidas:
        valor = no.pop(r)
        nota = f"{r}={valor}"
        no["description"] = f"{no.get('description', '')} ({nota})".strip()
    if no.get("type") == "object" or "properties" in no:
        no["additionalProperties"] = False
        no["required"] = list(no.get("properties", {}))
    for chave, valor in no.items():
        if chave in ("properties", "$defs", "definitions"):
            for subesquema in valor.values():   # mapas de nome -> esquema
                _ajustar(subesquema)
        elif chave not in ("required", "enum", "const", "description"):
            _ajustar(valor)
