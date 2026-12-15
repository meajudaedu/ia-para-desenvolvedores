"""Ponto de entrada no container: configuração, logs e uvicorn.

    AURORA_VERSAO          versão da imagem (vem do build)
    AURORA_PROMPT_VERSAO   versão do responder-empresa (do build)
    P6_DADOS               pasta do ERP da Aurora (volume)
    P6_CHAVES              arquivo com os hashes das chaves
    P6_TRABALHADOR         0 desliga o trabalhador da fila
    ADMIN_CHAVE_FILE       segredo do administrador
    BANCO_APP_FILE         URL do PostgreSQL com o papel do app
    BANCO_PAINEL_FILE      URL com o papel do painel
"""
import json
import logging
import logging.config
import os
import sys
from pathlib import Path

import uvicorn

from .api import criar_app
from .banco import Banco
from .config import segredo
from .inquilinos import Chaves
from .plataforma import Plataforma
from .trabalhador import em_segundo_plano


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
    banco = Banco(segredo("BANCO_APP"), segredo("BANCO_PAINEL"))
    plataforma = Plataforma(
        Path(os.environ.get("P6_DADOS", "trabalho")), banco,
        int(os.environ.get("AURORA_PROMPT_VERSAO", "1")), versao)
    if os.environ.get("P6_TRABALHADOR", "1") != "0":
        em_segundo_plano(plataforma)
    chaves = Chaves(Path(os.environ.get("P6_CHAVES",
                                        "trabalho/chaves.json")))
    return criar_app(plataforma, chaves, segredo("ADMIN_CHAVE"))


def main() -> None:
    logging.config.dictConfig(LOGS)
    uvicorn.run(montar(), host="0.0.0.0", port=8026,
                log_config=LOGS, proxy_headers=False)


if __name__ == "__main__":
    main()
