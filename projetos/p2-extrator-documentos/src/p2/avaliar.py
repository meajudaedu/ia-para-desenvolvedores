"""Mede o extrator nos 30 documentos do conjunto de teste.

    uv run python -m p2.avaliar

Três números (capítulo 22):
  acerto por campo   leitura igual ao impresso, campo a campo
  destino certo      lançar, conciliar, revisar ou encaminhar
  erro silencioso    documento que passou sem revisão com algum
                     campo errado; é o erro que custa caro

Critério do projeto: nenhum documento com defeito passa sem
revisão. Com as leituras escritas à mão, o número mede o
encanamento; grave leituras reais para medir um modelo.
"""
import re
from collections import Counter
from datetime import date
from decimal import Decimal

from cap12.validadores import limpar_cnpj

from . import banco, extrator, leituras
from .conjunto import DADOS, HOJE, carregar

CAMPOS = ("tipo", "emitente", "emitente_cnpj", "destinatario_cnpj",
          "numero", "data", "vencimento", "valor", "chave_acesso",
          "linha_digitavel")


def normalizar(campo: str, valor):
    if valor is None:
        return None
    if campo.endswith("cnpj"):
        return limpar_cnpj(str(valor))
    if campo in ("numero", "linha_digitavel"):
        return re.sub(r"\D", "", str(valor)).lstrip("0")
    if campo == "valor":
        return Decimal(str(valor))
    if campo in ("data", "vencimento"):
        return date.fromisoformat(str(valor))
    return " ".join(str(valor).split()).upper()


def errados(verdade: dict, lido: dict | None) -> list[str]:
    lido = lido or {}
    return [c for c in CAMPOS if verdade.get(c) is not None
            and normalizar(c, verdade[c]) != normalizar(c, lido.get(c))]


def avaliar(provedor=None) -> dict:
    provedor = provedor or leituras.provedor()
    con = banco.abrir()
    certos, total = Counter(), Counter()
    destino_certo, passaram_com_defeito, silenciosos = 0, [], []
    for doc in carregar():
        r = extrator.processar(con, DADOS / "documentos"
                               / doc["arquivo"], provedor,
                               "gravado", HOJE)
        lido = banco.documento(con, r.id)["lido"]
        erros = errados(doc["verdade"], lido)
        for c in CAMPOS:
            if doc["verdade"].get(c) is not None:
                total[c] += 1
                certos[c] += c not in erros
        destino_certo += r.destino == doc["destino"]
        passou = r.destino in ("lancar", "conciliar")
        if passou and doc["defeito"]:
            passaram_com_defeito.append(doc["arquivo"])
        if passou and erros:
            silenciosos.append((doc["arquivo"], erros))
    return {"certos": certos, "total": total,
            "destino_certo": destino_certo,
            "documentos": len(carregar()),
            "automaticos": sum(1 for d in banco.listar(con)
                               if d["situacao"] == "automatico"),
            "passaram_com_defeito": passaram_com_defeito,
            "silenciosos": silenciosos}


def main() -> None:
    r = avaliar()
    n = r["documentos"]
    print("acerto por campo")
    for c in CAMPOS:
        print(f"  {c:18} {r['certos'][c]:>3} de {r['total'][c]:<3}")
    soma_c, soma_t = sum(r["certos"].values()), sum(r["total"].values())
    print(f"  {'todos':18} {soma_c:>3} de {soma_t:<3}"
          f" ({100 * soma_c / soma_t:.1f}%)")
    print(f"destino certo: {r['destino_certo']} de {n}")
    print(f"sem revisão: {r['automaticos']} de {n}")
    print(f"com defeito e sem revisão: "
          f"{len(r['passaram_com_defeito'])}")
    for arquivo, campos in r["silenciosos"]:
        print(f"erro silencioso: {arquivo} ({', '.join(campos)})")


if __name__ == "__main__":
    main()
