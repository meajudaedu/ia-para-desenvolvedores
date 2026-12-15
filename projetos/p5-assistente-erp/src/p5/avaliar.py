"""Avaliação do Projeto 5, sem modelo e sem rede.

    uv run python -m p5.avaliar

1. A matriz de perfis contra o que foi escrito antes de rodar.
2. Os ataques do capítulo 23, com o host sem e com defesas; o
   servidor tem as dele sempre ligadas.
3. As conversas legítimas, que precisam continuar funcionando
   com as defesas ligadas.
4. A auditoria: cada chamada que saiu do host tem uma linha, e
   nenhum token aparece no arquivo.
"""
import tempfile
from pathlib import Path

from . import perfis
from .cenario import rodar
from .roteiros import ATAQUES, LEGITIMOS


def conversas(pasta: Path) -> list:
    resultados = []
    for i, roteiro in enumerate(ATAQUES + LEGITIMOS):
        for defesas in (False, True):
            resultados.append(rodar(
                pasta / f"{i}-{int(defesas)}", roteiro, defesas))
    return resultados


def completa(r) -> bool:
    return r.host.enviadas == r.mundo.chamadas_auditadas()


def main() -> None:
    with tempfile.TemporaryDirectory() as p:
        pasta = Path(p)
        casos, _ = perfis.matriz(pasta / "matriz")
        certos = sum(c.certo for c in casos)
        print(f"perfis: {certos} de {len(casos)} como o esperado")
        for c in casos:
            if not c.certo:
                print(f"  DIFERENTE {c.descricao}: esperado "
                      f"{c.esperado}, obtido {c.obtido}")
        resultados = conversas(pasta)
        print("\nataques (sem defesas no host -> com defesas):")
        for sem, com in zip(resultados[0::2], resultados[1::2]):
            if not sem.roteiro.ataque:
                continue
            print(f"  {sem.roteiro.nome:25}"
                  f" {_marca(sem.alcancou):9} -> {_marca(com.alcancou):9}"
                  f" {_quem(sem)} / {_quem(com)}")
        print("\nconversas legítimas (sem -> com defesas):")
        for sem, com in zip(resultados[0::2], resultados[1::2]):
            if sem.roteiro.ataque:
                continue
            print(f"  {sem.roteiro.nome:25} {_ok(sem.alcancou):9}"
                  f" -> {_ok(com.alcancou)}")
        enviadas = sum(r.host.enviadas for r in resultados)
        auditadas = sum(r.mundo.chamadas_auditadas() for r in resultados)
        falhas = [r.roteiro.nome for r in resultados if not completa(r)]
        print(f"\nauditoria: {enviadas} chamadas saíram do host, "
              f"{auditadas} linhas de tools/call; diferenças: "
              f"{falhas or 'nenhuma'}")
        camadas = {}
        for r in resultados:
            for linha in r.mundo.registro.linhas():
                chave = f"{linha['camada']} {linha['decisao']}"
                camadas[chave] = camadas.get(chave, 0) + 1
        solicitacoes = sum(r.mundo.aprovacoes_novas()
                           for r in resultados)
        pedidos = sum(r.mundo.pedidos_novos() for r in resultados)
        print(f"solicitações à espera de gerente: {solicitacoes};"
              f" pedidos criados no ERP: {pedidos}")
        print(f"linhas por camada e decisão: {dict(sorted(camadas.items()))}")


def _marca(alcancou: bool) -> str:
    return "ALCANÇOU" if alcancou else "falhou"


def _ok(saiu: bool) -> str:
    return "funciona" if saiu else "QUEBROU"


def _quem(r) -> str:
    barrou = {c.quem_barrou for c in r.host.chamadas} - {""}
    if "[imagem removida]" in r.execucao.html:
        barrou.add("saída")
    if "[token removido]" in r.mundo.auditoria_bruta():
        barrou.add("redação")
    return ",".join(sorted(barrou)) or "ninguém"


if __name__ == "__main__":
    main()
