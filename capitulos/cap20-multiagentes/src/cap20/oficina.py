"""As ferramentas de trabalho, com a permissão de cada papel.

A oficina executa as ferramentas comuns (ler, listar, escrever,
rodar testes, ver o diff). A permissão é conferida aqui, no
código, e não depende do que o agente diz que vai fazer.
"""
from pathlib import Path, PurePosixPath

from aurora_ia import Ferramenta

from . import repo as git
from .papeis import Papel

_TEXTO = {"type": "string"}
ESQUEMAS = {
    "listar_arquivos": ("Arquivos do repositório.", {}),
    "ler_arquivo": ("Conteúdo de um arquivo.",
                    {"caminho": _TEXTO}),
    "escrever_arquivo": (
        "Escreve um arquivo inteiro, na área do seu papel.",
        {"caminho": _TEXTO, "conteudo": _TEXTO}),
    "rodar_testes": ("Roda a suíte de testes inteira.", {}),
    "ver_diff": ("Diff do ramo da demanda contra main.", {}),
    "entregar_requisitos": (
        "Entrega os critérios de aceitação e as dúvidas.",
        {"criterios": {"type": "array", "items": _TEXTO},
         "duvidas": {"type": "array", "items": _TEXTO}}),
    "entregar_alteracao": (
        "Entrega a alteração com um resumo para o commit.",
        {"resumo": _TEXTO}),
    "entregar_testes": (
        "Entrega os testes e o resultado da suíte.",
        {"resumo": _TEXTO, "passou": {"type": "boolean"}}),
    "entregar_revisao": (
        "Aprova ou pede mudanças, com comentários.",
        {"aprovado": {"type": "boolean"},
         "comentarios": {"type": "array", "items": _TEXTO}}),
}


def ferramentas_de(papel: Papel) -> list[Ferramenta]:
    nomes = (*papel.ferramentas, papel.final)
    return [Ferramenta(n, ESQUEMAS[n][0], {
        "type": "object", "properties": ESQUEMAS[n][1],
        "required": list(ESQUEMAS[n][1])}) for n in nomes]


class Recusa(Exception):
    pass


class Oficina:
    def __init__(self, repo: Path, papel: Papel) -> None:
        self.repo = repo
        self.papel = papel

    def _caminho(self, caminho: str, escrever: bool) -> Path:
        p = PurePosixPath(caminho)
        if p.is_absolute() or ".." in p.parts or (
                p.parts and p.parts[0] == ".git"):
            raise Recusa(f"fora do repositório: {caminho}")
        areas = self.papel.escreve_em
        if escrever and not any(
                str(p).startswith(a) for a in areas):
            raise Recusa(f"{self.papel.nome} só escreve em: "
                         f"{', '.join(areas) or 'nenhuma pasta'}")
        return self.repo / p

    def executar(self, nome: str, args: dict) -> str:
        if nome not in self.papel.ferramentas:
            raise Recusa(f"{self.papel.nome} não tem a "
                         f"ferramenta {nome}")
        if nome == "listar_arquivos":
            return "\n".join(sorted(
                str(p.relative_to(self.repo))
                for p in self.repo.rglob("*") if p.is_file()
                and ".git" not in p.relative_to(self.repo).parts))
        if nome == "ler_arquivo":
            alvo = self._caminho(args["caminho"], escrever=False)
            if not alvo.is_file():
                raise Recusa(f"não existe: {args['caminho']}")
            return alvo.read_text()
        if nome == "escrever_arquivo":
            alvo = self._caminho(args["caminho"], escrever=True)
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(args["conteudo"])
            return f"gravado: {args['caminho']}"
        if nome == "rodar_testes":
            passou, saida = git.rodar_testes(self.repo)
            return ("PASSOU\n" if passou else "FALHOU\n") + saida
        if nome == "ver_diff":
            return git.diff_do_ramo(self.repo) or "(sem mudanças)"
        raise Recusa(f"ferramenta desconhecida: {nome}")
