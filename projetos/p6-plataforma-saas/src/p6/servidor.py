"""Ponto de entrada no container: configuração, logs e uvicorn.

    AURORA_VERSAO          versão da imagem (vem do build)
    AURORA_PROMPT_VERSAO   versão do responder-empresa (do build)
    P6_DADOS               pasta do consumo (volume)
    P6_CHAVES              arquivo com os hashes das chaves
    ADMIN_CHAVE_FILE       segredo do administrador
"""
import json
import logging
import logging.config
import os
import sys
from pathlib import Path

import uvicorn

from .api import criar_app
from .config import segredo
from .inquilinos import Chaves
from .plataforma import Plataforma


class Json(logging.Formatter):
    """Uma linha JSON por evento, como no capítulo 25."""

    def format(self, r: logging.LogRecord) -> str:
        return json.dumps({
            "momento": self.formatTime(r, "%Y-%m-%dT%H:%M:%S"),
            "nivel": r.levelname, "origem": r.name,
            "mensagem": r.getMessage()}, ensure_ascii=False)


LOGS = {"version": 1, "disable_existing_loggers": False,
        "formatters": {"json": {"()": Json}},
        "handlers": {"saida": {"class": "logging.StreamHandler",
                               "formatter": "json",
                               "stream": "ext://sys.stdout"}},
        "root": {"handlers": ["saida"], "level": "INFO"}}


def montar():
    versao = os.environ.get("AURORA_VERSAO", "desenvolvimento")
    if os.environ.get("AURORA_FALHA_PROPOSITAL"):
        # Só para o ensaio: uma versão que não sobe.
        sys.exit(f"versão {versao} com defeito proposital")
    plataforma = Plataforma(
        Path(os.environ.get("P6_DADOS", "trabalho")),
        int(os.environ.get("AURORA_PROMPT_VERSAO", "1")), versao)
    chaves = Chaves(Path(os.environ.get("P6_CHAVES",
                                        "trabalho/chaves.json")))
    return criar_app(plataforma, chaves, segredo("ADMIN_CHAVE"))


def main() -> None:
    logging.config.dictConfig(LOGS)
    uvicorn.run(montar(), host="0.0.0.0", port=8026,
                log_config=LOGS, proxy_headers=False)


if __name__ == "__main__":
    main()
