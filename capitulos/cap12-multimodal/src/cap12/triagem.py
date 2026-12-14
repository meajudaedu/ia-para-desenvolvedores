"""Do arquivo ao destino: confere o arquivo, pede a leitura ao
modelo com saída estruturada e confere o que voltou.
"""
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path

from aurora_ia import Anexo, estrito
from cap07.biblioteca import carregar, renderizar
from pydantic import ValidationError

from .conferencia import conferir
from .modelos import DocumentoLido

PROMPT = carregar("triar-documento", 1)
ESQUEMA = estrito(DocumentoLido.model_json_schema())
TIPOS = {".png": "image/png", ".jpg": "image/jpeg",
         ".jpeg": "image/jpeg", ".webp": "image/webp",
         ".pdf": "application/pdf"}
LIMITE_BYTES = 10 * 1024 * 1024


@dataclass
class Triagem:
    arquivo: str
    destino: str
    motivos: list[str] = field(default_factory=list)
    lido: DocumentoLido | None = None
    chamadas: int = 0


def triar(caminho: Path, provedor, modelo: str,
          hoje: date) -> Triagem:
    nome = caminho.name
    tipo = TIPOS.get(caminho.suffix.lower())
    if tipo is None:
        return Triagem(nome, "revisao", ["formato não aceito"])
    dados = caminho.read_bytes()
    if len(dados) > LIMITE_BYTES:
        return Triagem(nome, "revisao", ["arquivo grande demais"])
    sistema, usuario = renderizar(PROMPT, arquivo=nome)
    usuario = replace(usuario,
                      anexos=(Anexo(tipo, dados, nome),))
    r = provedor.gerar([sistema, usuario], modelo=modelo,
                       max_tokens=PROMPT.max_tokens,
                       esquema=ESQUEMA)
    if r.motivo_parada in ("recusa", "limite"):
        return Triagem(nome, "revisao",
                       [f"resposta interrompida: "
                        f"{r.motivo_parada}"], chamadas=1)
    try:
        lido = DocumentoLido.model_validate_json(r.texto)
    except ValidationError as e:
        return Triagem(nome, "revisao",
                       [f"resposta fora do contrato: "
                        f"{e.error_count()} erro(s)"], chamadas=1)
    destino, motivos = conferir(lido, hoje)
    return Triagem(nome, destino, motivos, lido, chamadas=1)
