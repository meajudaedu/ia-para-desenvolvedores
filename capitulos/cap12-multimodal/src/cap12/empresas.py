"""Empresas fictícias dos documentos de exemplo."""
from .sinteticos import cnpj

AURORA = cnpj("223344550001")
QUIMICA_CERRADO = cnpj("345678120001")
TRANSPORTES_PLANALTO = cnpj("456781230001")
EMBALAGENS_GOIAS = cnpj("567812340001")
PAPELARIA_NOVA_ERA = cnpj("12ABC34501DE")   # alfanumérico


def formatar(c: str) -> str:
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"
