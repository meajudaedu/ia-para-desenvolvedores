"""Leitura de um diff unificado (git diff) arquivo por arquivo.

O revisor precisa de duas coisas que o texto cru do diff não dá
de graça: o número de cada linha no arquivo novo, para mandar ao
modelo e para conferir o que ele aponta, e a lista de linhas que
a branch acrescentou, que são as únicas que um comentário pode
apontar.
"""
import re
from dataclasses import dataclass, field

CABECALHO = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass
class ArquivoAlterado:
    caminho: str
    novo: bool = False
    removido: bool = False
    # (número no arquivo novo ou None, sinal, texto)
    linhas: list[tuple[int | None, str, str]] = field(
        default_factory=list)

    @property
    def adicionadas(self) -> dict[int, str]:
        return {n: t for n, s, t in self.linhas
                if s == "+" and n is not None}

    @property
    def removidas(self) -> int:
        return sum(1 for _, s, _ in self.linhas if s == "-")

    def numerado(self) -> str:
        """O diff do arquivo com o número de cada linha nova."""
        estado = "novo" if self.novo else "alterado"
        saida = [f"arquivo: {self.caminho} ({estado})"]
        for n, sinal, texto in self.linhas:
            if sinal == "@":
                saida.append("     ...")
                continue
            numero = f"{n:4}" if n is not None else "    "
            saida.append(f"{numero} {sinal} {texto}")
        return "\n".join(saida)


def ler(texto: str) -> list[ArquivoAlterado]:
    arquivos: list[ArquivoAlterado] = []
    atual: ArquivoAlterado | None = None
    linha_nova, novo = 0, False
    for bruta in texto.splitlines():
        if bruta.startswith("diff --git "):
            atual = None
            continue
        if bruta.startswith("--- "):
            novo = bruta == "--- /dev/null"
            continue
        if bruta.startswith("+++ "):
            if bruta == "+++ /dev/null":       # arquivo apagado
                atual = ArquivoAlterado("", removido=True)
            else:
                atual = ArquivoAlterado(bruta[6:], novo=novo)
                arquivos.append(atual)
            continue
        if atual is None or atual.removido:
            continue
        if m := CABECALHO.match(bruta):
            linha_nova = int(m.group(1))
            if atual.linhas:
                atual.linhas.append((None, "@", ""))
            continue
        sinal, resto = bruta[:1], bruta[1:]
        if sinal == "+":
            atual.linhas.append((linha_nova, "+", resto))
            linha_nova += 1
        elif sinal == " ":
            atual.linhas.append((linha_nova, " ", resto))
            linha_nova += 1
        elif sinal == "-":
            atual.linhas.append((None, "-", resto))
    return arquivos
