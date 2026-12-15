"""O relatório da revisão, no terminal e como comentário de PR."""
import json
import textwrap
from dataclasses import asdict

from .assistente import Relatorio

TITULOS = {"bloqueia": "Bloqueios (regras)",
           "atencao": "Pontos de atenção",
           "info": "Para saber"}


def _linha(a) -> str:
    extra = f" (também: {a.tambem_por})" if a.tambem_por else ""
    return f"[{a.fonte}] {a.onde}: {a.texto}{extra}"


def terminal(r: Relatorio) -> str:
    saida = [f"branch {r.branch}: {r.commits} commit(s), "
             f"{r.arquivos} arquivo(s), +{r.linhas_mais} "
             f"-{r.linhas_menos}",
             f"situação: {r.situacao}"]
    for nivel, titulo in TITULOS.items():
        lista = r.de_nivel(nivel)
        if not lista:
            continue
        saida.append(f"{titulo}: {len(lista)}")
        for a in lista:
            saida.append(textwrap.fill(
                _linha(a), 66, initial_indent="- ",
                subsequent_indent="  "))
    for d in r.descartados:
        saida.append(textwrap.fill(
            f"descartado: {d}", 66, initial_indent="- ",
            subsequent_indent="  "))
    saida.append(f"modelo: {r.chamadas} chamada(s), {r.do_cache} "
                 f"do cache, {r.tokens_entrada} + {r.tokens_saida} "
                 f"tokens, US$ {r.custo_usd:.4f}")
    return "\n".join(saida)


def _frase(texto: str) -> str:
    texto = texto.strip()
    return texto if texto.endswith((".", "!", "?")) else texto + "."


def markdown(r: Relatorio) -> str:
    partes = [f"## Revisão automática: `{r.branch}`", "",
              f"**Situação:** {r.situacao}. O assistente não aprova "
              "branches; o merge é decisão de quem revisa.", ""]
    for nivel, titulo in TITULOS.items():
        lista = r.de_nivel(nivel)
        if lista:
            partes += [f"### {titulo}", ""]
            for a in lista:
                texto = _frase(a.texto)
                if a.sugestao:
                    texto += f" Sugestão: {_frase(a.sugestao)}"
                partes.append(f"- `{a.onde}` ({a.fonte}) {texto}")
            partes.append("")
    if r.testes_guardados:
        partes += ["Testes sugeridos guardados em: "
                   + ", ".join(f"`{t}`" for t in r.testes_guardados),
                   ""]
    if r.descartados:
        partes += [f"<details><summary>{len(r.descartados)} "
                   "comentário(s) descartado(s)</summary>", ""]
        partes += [f"- {d}" for d in r.descartados]
        partes += ["", "</details>", ""]
    partes.append(f"_{r.chamadas} chamada(s) ao modelo, US$ "
                  f"{r.custo_usd:.4f}._")
    return "\n".join(partes)


def como_json(r: Relatorio) -> str:
    d = asdict(r)
    d["situacao"] = r.situacao
    d["custo_usd"] = str(r.custo_usd)
    return json.dumps(d, ensure_ascii=False, indent=2)
