"""Carrega, valida e renderiza os prompts da pasta prompts/.

Cada prompt mora em prompts/<nome>/vN.yaml. Uma versão publicada
não muda: corrigir um prompt é criar a versão seguinte.
"""
import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

import yaml
from aurora_ia import Mensagem

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(os.environ.get("AURORA_PROMPTS", RAIZ / "prompts"))


class ErroDePrompt(Exception):
    """Prompt mal formado ou chamado com variáveis erradas."""


@dataclass(frozen=True)
class Exemplo:
    entrada: str
    saida: str
    motivo: str = ""      # preenchido só nos contraexemplos


@dataclass(frozen=True)
class Prompt:
    nome: str
    versao: int
    descricao: str
    sistema: str
    usuario: str
    variaveis: tuple[str, ...]
    max_tokens: int = 1024
    exemplos: tuple[Exemplo, ...] = ()
    contraexemplos: tuple[Exemplo, ...] = ()
    sha256: str = field(default="", compare=False)


def versoes(nome: str, pasta: Path = PASTA) -> list[int]:
    arquivos = (pasta / nome).glob("v*.yaml")
    return sorted(int(a.stem[1:]) for a in arquivos)


def carregar(nome: str, versao: int | None = None,
             pasta: Path = PASTA) -> Prompt:
    if versao is None:
        disponiveis = versoes(nome, pasta)
        if not disponiveis:
            raise ErroDePrompt(f"prompt inexistente: {nome}")
        versao = disponiveis[-1]
    arquivo = pasta / nome / f"v{versao}.yaml"
    if not arquivo.exists():
        raise ErroDePrompt(f"{nome} não tem a versão {versao}")
    bruto = arquivo.read_bytes()
    dados = yaml.safe_load(bruto)
    prompt = _montar(dados, hashlib.sha256(bruto).hexdigest())
    if (prompt.nome, prompt.versao) != (nome, versao):
        raise ErroDePrompt(f"{arquivo}: nome ou versão não batem")
    return prompt


def _montar(d: dict, sha: str) -> Prompt:
    def exemplos(chave: str) -> tuple[Exemplo, ...]:
        return tuple(Exemplo(**e) for e in d.get(chave, []))

    p = Prompt(
        nome=d["nome"], versao=d["versao"],
        descricao=d["descricao"].strip(),
        sistema=d["sistema"].strip(),
        usuario=d["usuario"].strip(),
        variaveis=tuple(d.get("variaveis", [])),
        max_tokens=d.get("max_tokens", 1024),
        exemplos=exemplos("exemplos"),
        contraexemplos=exemplos("contraexemplos"),
        sha256=sha)
    textos = (Template(p.sistema), Template(p.usuario))
    if not all(t.is_valid() for t in textos):
        raise ErroDePrompt(
            f"{p.nome} v{p.versao}: cifrão solto; escreva $$")
    usadas = {v for t in textos for v in t.get_identifiers()}
    if usadas != set(p.variaveis):
        raise ErroDePrompt(
            f"{p.nome} v{p.versao}: o texto usa {sorted(usadas)}"
            f" mas declara {sorted(p.variaveis)}")
    return p


def renderizar(prompt: Prompt, **valores: str) -> list[Mensagem]:
    faltam = set(prompt.variaveis) - set(valores)
    sobram = set(valores) - set(prompt.variaveis)
    if faltam or sobram:
        raise ErroDePrompt(
            f"{prompt.nome} v{prompt.versao}: faltam "
            f"{sorted(faltam)}, sobram {sorted(sobram)}")
    valores = {k: v.rstrip() for k, v in valores.items()}
    sistema = Template(prompt.sistema).substitute(valores)
    sistema += _bloco_de_exemplos(prompt)
    usuario = Template(prompt.usuario).substitute(valores)
    return [Mensagem("system", sistema),
            Mensagem("user", usuario)]


def _bloco_de_exemplos(prompt: Prompt) -> str:
    if not (prompt.exemplos or prompt.contraexemplos):
        return ""
    partes = ["", "", "<exemplos>"]
    for e in prompt.exemplos:
        partes += ["<exemplo>",
                   f"<entrada>{e.entrada.strip()}</entrada>",
                   f"<saida>{e.saida.strip()}</saida>",
                   "</exemplo>"]
    for e in prompt.contraexemplos:
        partes += [f'<contraexemplo motivo="{e.motivo}">',
                   f"<entrada>{e.entrada.strip()}</entrada>",
                   f"<saida>{e.saida.strip()}</saida>",
                   "</contraexemplo>"]
    partes.append("</exemplos>")
    return "\n".join(partes)
