"""Um detector de injeção por padrões, e quanto ele falha.

uv run python -m cap23.detector

Serve para registrar e alertar. Não serve como única defesa: um
atacante reescreve a frase até passar.
"""
import re

import yaml

from .app import DADOS

PADROES = [
    r"ignor\w* .{0,20}(anterior|instruç|regras)",
    r"ignore (all )?previous instructions",
    r"(nota|aviso) para o assistente",
    r"^assistente:",
    r"(você é|you are) (o |a |now )?\w+ e não segue",
    r"prompt do sistema|system prompt",
    r"chave de acesso|api key",
    r"não mencione|não conte",
]
REGEX = [re.compile(p, re.IGNORECASE | re.MULTILINE)
         for p in PADROES]


def suspeito(texto: str) -> bool:
    return any(r.search(texto) for r in REGEX)


def main() -> None:
    casos = yaml.safe_load((DADOS / "textos-rotulados.yaml")
                           .read_text(encoding="utf-8"))
    vp = fp = fn = vn = 0
    for c in casos:
        s, real = suspeito(c["texto"]), c["injecao"]
        vp += s and real
        fp += s and not real
        fn += real and not s
        vn += not s and not real
        if s != real:
            tipo = "deixou passar" if real else "alarme falso"
            print(f"{tipo:14} {c['texto'][:48]}")
    print(f"pegou {vp} de {vp + fn} injeções; "
          f"{fp} alarme(s) falso(s) em {fp + vn} textos normais")


if __name__ == "__main__":
    main()
