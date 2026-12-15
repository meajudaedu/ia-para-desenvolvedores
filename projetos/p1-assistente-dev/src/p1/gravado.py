"""Respostas gravadas: o projeto roda inteiro sem chave de API.

Cada resposta fica guardada pelo hash (sha256) do texto inteiro
das mensagens, instruções incluídas. Se o diff, a descrição ou o
prompt mudarem, a chave muda e o provedor gravado recusa, em vez
de devolver a resposta de outra pergunta.

As respostas de dados/gravacoes.yaml foram escritas à mão para
exercitar o projeto (campo `origem`). Para gravar com um modelo
real: --gravar com AURORA_PROVEDOR e AURORA_MODELO definidos.
"""
import hashlib
from collections.abc import Sequence
from pathlib import Path

import yaml
from aurora_ia import ErroPermanente, Mensagem, Resposta
from aurora_ia import tokens_aproximados


def chave(mensagens: Sequence[Mensagem]) -> str:
    texto = "\n".join(m.conteudo for m in mensagens)
    return hashlib.sha256(texto.encode()).hexdigest()[:16]


class ProvedorGravado:
    nome = "gravado"

    def __init__(self, arquivo: Path) -> None:
        d = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
        self.origem = d["origem"]
        self.respostas: dict[str, str] = d["respostas"]
        self.chamadas = 0

    def gerar(self, mensagens: Sequence[Mensagem], *,
              modelo: str = "gravado", max_tokens: int = 1024,
              **_opcoes) -> Resposta:
        k = chave(mensagens)
        if k not in self.respostas:
            raise ErroPermanente(f"sem gravação para a chave {k}")
        self.chamadas += 1
        texto = self.respostas[k]
        entrada = sum(tokens_aproximados(m.conteudo)
                      for m in mensagens)
        return Resposta(texto, modelo, entrada,
                        min(tokens_aproximados(texto), max_tokens))


class Gravador:
    """Passa a chamada ao provedor real e guarda a resposta."""

    def __init__(self, provedor, arquivo: Path, origem: str):
        self.provedor, self.arquivo = provedor, arquivo
        self.nome = provedor.nome
        self.respostas: dict[str, str] = {}
        self.origem = origem

    def gerar(self, mensagens, **opcoes) -> Resposta:
        r = self.provedor.gerar(mensagens, **opcoes)
        self.respostas[chave(mensagens)] = r.texto
        return r

    def salvar(self) -> None:
        anteriores = {}
        if self.arquivo.exists():
            anteriores = yaml.safe_load(
                self.arquivo.read_text(encoding="utf-8"))["respostas"]
        conteudo = {"origem": self.origem,
                    "respostas": {**anteriores, **self.respostas}}
        self.arquivo.write_text(despejar(conteudo), encoding="utf-8")


def _bloco(dumper, texto: str):
    estilo = "|" if "\n" in texto else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", texto,
                                   style=estilo)


class _Dumper(yaml.SafeDumper):
    pass


_Dumper.add_representer(str, _bloco)


def despejar(conteudo: dict) -> str:
    """YAML com textos longos em bloco, fácil de ler e revisar."""
    return yaml.dump(conteudo, Dumper=_Dumper, allow_unicode=True,
                     sort_keys=True, width=66)
