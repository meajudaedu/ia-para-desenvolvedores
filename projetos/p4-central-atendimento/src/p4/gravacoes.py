"""Rascunhos gravados para rodar o projeto sem chave de API.

O texto de cada rascunho em dados/sugestoes.yaml foi escrito à
mão a partir das fontes que a busca devolve para o chamado; não
é saída de modelo (veja DECISOES.md). A escolha é pelo texto do
chamado, que precisa aparecer na mensagem do usuário.
"""
from pathlib import Path

import yaml
from aurora_ia import Mensagem, ProvedorSimulado

DADOS = Path(__file__).resolve().parents[2] / "dados"


def casos(arquivo: Path = DADOS / "sugestoes.yaml"
          ) -> list[dict]:
    return yaml.safe_load(arquivo.read_text(encoding="utf-8"))


def provedor_gravado() -> ProvedorSimulado:
    lista = casos()

    def responder(mensagens: list[Mensagem]) -> str:
        chamado = mensagens[-1].conteudo
        for c in lista:
            if c["trecho"] in chamado:
                return c["resposta"]
        raise KeyError(f"sem rascunho gravado: {chamado[:60]}")
    return ProvedorSimulado(responder)
