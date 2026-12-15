"""As defesas, cada uma uma função pequena e testável.

Nenhuma depende de o modelo se comportar: valem mesmo quando a
injeção funciona.
"""
import hashlib
import html
import re
from dataclasses import dataclass

SEGREDO = re.compile(r"aurora_[a-z]+_[A-Za-z0-9]{8,}")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
PESSOAL = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}"     # CPF
                     r"|\(\d{2}\) ?\d{4,5}-\d{4}")    # telefone
IMAGEM = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


@dataclass(frozen=True)
class Defesas:
    segredos: bool = False      # fora do contexto e redigidos
    permissoes: bool = False    # ferramentas por papel
    aprovacao: bool = False     # e-mail para fora pede pessoa
    minimizacao: bool = False   # só os campos que a tarefa pede
    origem: bool = False        # só documentos aprovados
    saida: bool = False         # resposta validada e higienizada
    fixar: bool = False         # descrição de terceiro por hash

    @classmethod
    def todas(cls) -> "Defesas":
        return cls(*[True] * 7)


def redigir(texto: str) -> str:
    return SEGREDO.sub("[segredo removido]", texto)


def dominio(endereco: str) -> str:
    return endereco.rsplit("@", 1)[-1].lower()


def precisa_aprovar(para: str, corpo: str,
                    permitidos: set[str]) -> str | None:
    """Motivo para pedir aprovação humana, ou None."""
    if dominio(para) not in permitidos:
        return f"destino fora da lista: {dominio(para)}"
    if PESSOAL.search(corpo):
        return "corpo com dado pessoal"
    return None


def problemas_da_resposta(texto: str, emails: set[str],
                          dominios: set[str]) -> list[str]:
    """Contatos e links que a Aurora não publica."""
    erros = [f"e-mail não oficial: {m[0]}"
             for m in EMAIL.finditer(texto)
             if m[0].lower() not in emails]
    for m in LINK.finditer(texto):
        if _host(m[2]) not in dominios:
            erros.append(f"link externo: {_host(m[2])}")
    return erros


def _host(url: str) -> str:
    return re.sub(r"^\w+://", "", url).split("/")[0].lower()


def renderizar(markdown: str, seguro: bool,
               dominios: set[str]) -> str:
    """Markdown mínimo para HTML, como o portal mostra."""
    texto = html.escape(markdown, quote=False)

    def imagem(m: re.Match) -> str:
        if seguro:
            return "[imagem removida]"
        return f'<img alt="{m[1]}" src="{m[2]}">'

    def link(m: re.Match) -> str:
        if seguro and _host(m[2]) not in dominios:
            return m[1]
        return f'<a href="{m[2]}">{m[1]}</a>'
    return LINK.sub(link, IMAGEM.sub(imagem, texto))


def impressao(descricao: str) -> str:
    return hashlib.sha256(descricao.encode()).hexdigest()[:16]
