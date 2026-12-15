"""Confere uma proposta ou um plano de 30, 60 e 90 dias.

    uv run python -m cap26.conferir exemplo/ipe/proposta.md
    uv run python -m cap26.conferir --tipo plano exemplo/plano.md

Os critérios são objetivos de propósito: seções que não podem
faltar, preço com data de consulta, risco com mitigação e dono,
indicador com linha de base e meta, cada etapa do plano com
entrega e critério, e nenhuma promessa que ninguém consegue
cumprir. Passar aqui não torna a proposta boa; só garante que
ela não esqueceu nada que o cliente vai cobrar depois.
"""
import argparse
import re
import sys
import textwrap
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

VALIDADE_PRECOS = 90

SECOES_PROPOSTA = (
    "Diagnóstico", "Problema escolhido", "Alternativas sem IA",
    "Solução proposta", "Arquitetura", "Custo", "Riscos",
    "Indicadores", "Plano de 30, 60 e 90 dias",
    "Fora do escopo", "Critérios de aceite")
SECOES_PLANO = ("Ponto de partida", "Dias 1 a 30",
                "Dias 31 a 60", "Dias 61 a 90", "Revisão")
ETAPAS = ("Dias 1 a 30", "Dias 31 a 60", "Dias 61 a 90")
ROTULOS_PROPOSTA = ("Entrega", "Critério")
ROTULOS_PLANO = ("Meta", "Projeto", "Critério")

# Promessas que nenhum sistema com modelo consegue cumprir.
PROMESSAS = (r"100\s*%", r"garantid[oa]s?", r"zero erros?",
             r"sem erros?", r"nunca erra", r"revolucion\w*",
             r"substitui(r)? (toda|todo|a equipe)")
CONSULTADO = re.compile(
    r"[Cc]onsultad[oa]s? em (\d{1,2}/\d{1,2}/\d{4})")


@dataclass
class Relatorio:
    problemas: list[str] = field(default_factory=list)
    conferidos: list[str] = field(default_factory=list)

    def ok(self, texto: str) -> None:
        self.conferidos.append(texto)

    def falha(self, texto: str) -> None:
        self.problemas.append(texto)

    @property
    def aprovado(self) -> bool:
        return not self.problemas


def secoes(texto: str, nivel: int = 2) -> dict[str, str]:
    """Corpo de cada título do nível pedido, pelo nome."""
    marca = "#" * nivel + " "
    atual, corpo = None, {}
    for linha in texto.splitlines():
        if linha.startswith(marca):
            atual = linha[len(marca):].strip()
            corpo[atual] = ""
        elif nivel > 1 and linha.startswith(
                "#" * (nivel - 1) + " "):
            atual = None
        elif atual is not None:
            corpo[atual] += linha + "\n"
    return corpo


def tabela(corpo: str) -> list[dict[str, str]]:
    """Primeira tabela Markdown do corpo, como lista de linhas."""
    linhas = [l.strip() for l in corpo.splitlines()
              if l.strip().startswith("|")]
    if len(linhas) < 2:
        return []
    def celulas(l: str) -> list[str]:
        return [c.strip() for c in l.strip("|").split("|")]
    cabecalho = celulas(linhas[0])
    return [dict(zip(cabecalho, celulas(l))) for l in linhas[2:]]


def conferir_colunas(rel: Relatorio, nome: str, corpo: str,
                     colunas: tuple[str, ...]) -> None:
    linhas = tabela(corpo)
    if not linhas:
        rel.falha(f"{nome}: falta a tabela")
        return
    antes = len(rel.problemas)
    for i, linha in enumerate(linhas, 1):
        for col in colunas:
            if not linha.get(col, "").strip(" -—"):
                rel.falha(f"{nome}: linha {i} sem '{col}'")
    if len(rel.problemas) == antes:
        rel.ok(f"{nome}: {len(linhas)} linha(s) com "
               + ", ".join(colunas))


def conferir_etapas(rel: Relatorio, corpo: dict[str, str],
                    rotulos: tuple[str, ...]) -> None:
    for etapa in ETAPAS:
        texto = corpo.get(etapa)
        if texto is None:
            rel.falha(f"plano: falta '{etapa}'")
            continue
        faltam = [r for r in rotulos
                  if not re.search(rf"\*\*{r}:\*\*\s*\S", texto)]
        if faltam:
            rel.falha(f"{etapa}: falta " + ", ".join(faltam))
        else:
            rel.ok(f"{etapa}: " + ", ".join(rotulos))


def conferir_promessas(rel: Relatorio, texto: str) -> None:
    achadas = []
    for n, linha in enumerate(texto.splitlines(), 1):
        for p in PROMESSAS:
            m = re.search(p, linha, re.IGNORECASE)
            if m:
                achadas.append(f"linha {n}: '{m.group(0)}'")
    if achadas:
        rel.falha("promessa que ninguém cumpre: "
                  + "; ".join(achadas))
    else:
        rel.ok("nenhuma promessa absoluta")


def conferir_precos(rel: Relatorio, custo: str,
                    hoje: date) -> None:
    datas = CONSULTADO.findall(custo)
    if not datas:
        rel.falha("Custo: preço sem 'Consultado em dd/mm/aaaa'")
        return
    for d in datas:
        quando = datetime.strptime(d, "%d/%m/%Y").date()
        dias = (hoje - quando).days
        if dias > VALIDADE_PRECOS:
            rel.falha(f"Custo: preços de {d}, {dias} dias atrás")
        else:
            rel.ok(f"Custo: preços consultados em {d}")


def conferir_proposta(texto: str, hoje: date) -> Relatorio:
    rel = Relatorio()
    corpo = secoes(texto)
    faltam = [s for s in SECOES_PROPOSTA if s not in corpo]
    for s in faltam:
        rel.falha(f"falta a seção '{s}'")
    if not faltam:
        rel.ok(f"{len(SECOES_PROPOSTA)} seções obrigatórias")
    for s in ("Alternativas sem IA", "Fora do escopo"):
        if s in corpo and not re.search(r"^\s*- \S", corpo[s],
                                        re.MULTILINE):
            rel.falha(f"{s}: nenhum item")
    if "Custo" in corpo:
        conferir_precos(rel, corpo["Custo"], hoje)
    if "Riscos" in corpo:
        conferir_colunas(rel, "Riscos", corpo["Riscos"],
                         ("Mitigação", "Responsável"))
    if "Indicadores" in corpo:
        conferir_colunas(rel, "Indicadores", corpo["Indicadores"],
                         ("Linha de base", "Meta", "Como medir"))
    plano = corpo.get("Plano de 30, 60 e 90 dias", "")
    conferir_etapas(rel, secoes(plano, 3), ROTULOS_PROPOSTA)
    conferir_promessas(rel, texto)
    return rel


def conferir_plano(texto: str) -> Relatorio:
    rel = Relatorio()
    corpo = secoes(texto)
    for s in SECOES_PLANO:
        if s not in corpo:
            rel.falha(f"falta a seção '{s}'")
    conferir_etapas(rel, corpo, ROTULOS_PLANO)
    conferir_promessas(rel, texto)
    return rel


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cap26.conferir")
    ap.add_argument("arquivo", type=Path)
    ap.add_argument("--tipo", choices=("proposta", "plano"),
                    default="proposta")
    ap.add_argument("--hoje", type=date.fromisoformat,
                    default=date.today())
    args = ap.parse_args(argv)
    texto = args.arquivo.read_text(encoding="utf-8")
    if args.tipo == "proposta":
        rel = conferir_proposta(texto, args.hoje)
    else:
        rel = conferir_plano(texto)
    for marca, linhas in (("ok", rel.conferidos),
                          ("FALHA", rel.problemas)):
        for linha in linhas:
            print(textwrap.fill(linha, 64,
                                initial_indent=f"  {marca:7}",
                                subsequent_indent=" " * 9))
    print("aprovada" if rel.aprovado
          else f"reprovada: {len(rel.problemas)} problema(s)")
    return 0 if rel.aprovado else 1


if __name__ == "__main__":
    sys.exit(main())
