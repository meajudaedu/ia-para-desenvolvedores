"""A alternativa convencional: OCR (Tesseract) e expressões
regulares, com a mesma conferência do caminho multimodal.

  uv run python -m cap12.ocr dados/documentos

Precisa do programa tesseract com o idioma por (e do pdftoppm
para PDF). Só entende o leiaute dos documentos de exemplo: é
justamente essa a fraqueza das regras fixas.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from datetime import date, datetime
from pathlib import Path

from .conferencia import conferir
from .modelos import DocumentoLido

CNPJ = r"[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}"


def texto_por_ocr(caminho: Path) -> str:
    if caminho.suffix.lower() == ".pdf":
        with tempfile.TemporaryDirectory() as pasta:
            subprocess.run(["pdftoppm", "-r", "200", "-png",
                            "-f", "1", "-l", "1", str(caminho),
                            f"{pasta}/p"], check=True)
            return texto_por_ocr(next(Path(pasta).glob("*.png")))
    r = subprocess.run(["tesseract", str(caminho), "-", "-l",
                        "por"], capture_output=True, text=True,
                       check=True)
    return r.stdout


def _achar(padrao: str, texto: str) -> str | None:
    m = re.search(padrao, texto)
    return m.group(1) if m else None


def _valor(texto: str | None) -> str | None:
    if texto is None:
        return None
    return texto.replace(".", "").replace(",", ".")


def _data(texto: str | None):
    if texto is None:
        return None
    return datetime.strptime(texto, "%d/%m/%Y").date()


def ler(texto: str) -> DocumentoLido:
    cnpjs = re.findall(CNPJ, texto)
    if "DANFE" in texto:
        chave = _achar(r"((?:[0-9A-Z]{4} ){10}[0-9A-Z]{4})",
                       texto)
        return DocumentoLido(
            tipo="nota_fiscal", legibilidade="boa",
            emitente=None,
            emitente_cnpj=cnpjs[0] if cnpjs else None,
            destinatario_cnpj=(cnpjs[1] if len(cnpjs) > 1
                               else None),
            numero=_achar(r"NF-e nº ([\d.]+)", texto),
            data=_data(_achar(r"Emissão: (\S+)", texto)),
            vencimento=None,
            valor=_valor(_achar(r"NOTA: R\$ ([\d.,]+)",
                                texto)),
            chave_acesso=(chave.replace(" ", "") if chave
                          else None),
            linha_digitavel=None, observacoes=[])
    if "Vencimento" in texto:
        return DocumentoLido(
            tipo="boleto", legibilidade="boa", emitente=None,
            emitente_cnpj=cnpjs[0] if cnpjs else None,
            destinatario_cnpj=None, numero=None, data=None,
            vencimento=_data(_achar(r"Vencimento: (\S+)", texto)),
            valor=_valor(_achar(r"documento: R\$ ([\d.,]+)",
                                texto)),
            chave_acesso=None,
            linha_digitavel=_achar(r"(\d{5}\.\d{5} [\d. ]{40,})",
                                   texto),
            observacoes=[])
    if "Pix" in texto:
        return DocumentoLido(
            tipo="comprovante", legibilidade="boa",
            emitente=_achar(r"De: (.+)", texto),
            emitente_cnpj=None, destinatario_cnpj=None,
            numero=None,
            data=_data(_achar(r"Data: (\S+)", texto)),
            vencimento=None,
            valor=_valor(_achar(r"Valor: R\$ ([\d.,]+)", texto)),
            chave_acesso=None, linha_digitavel=None,
            observacoes=[])
    return DocumentoLido(
        tipo="outro",
        legibilidade="ruim" if not texto.strip() else "boa",
        emitente=None,
        emitente_cnpj=None, destinatario_cnpj=None, numero=None,
        data=None, vencimento=None, valor=None, chave_acesso=None,
        linha_digitavel=None, observacoes=[])


def principal() -> None:
    if not shutil.which("tesseract"):
        raise SystemExit("instale o tesseract (veja o README)")
    pasta = Path(sys.argv[1])
    hoje = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 \
        else date.today()
    for arquivo in sorted(pasta.iterdir()):
        try:
            lido = ler(texto_por_ocr(arquivo))
        except ValueError:
            print(f"{arquivo.name:32} revisao (data ilegível)")
            continue
        destino, motivos = conferir(lido, hoje)
        print(f"{arquivo.name:32} {destino}")
        for m in motivos:
            print(textwrap.fill(m, 66, initial_indent="  - ",
                                subsequent_indent="    "))


if __name__ == "__main__":
    principal()
