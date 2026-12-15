"""Ponto de entrada do painel no container.

Lê a configuração, sobe o painel do capítulo 24 com duas rotas a
mais (/vivo e /versao) e escreve os logs em JSON na saída padrão,
de onde o Docker os recolhe.
"""
import json
import logging
import logging.config
import os
import sys

import uvicorn

from cap24.painel import criar_app
from cap25.config import segredo, url_do_banco


class Json(logging.Formatter):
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
        # Só para o laboratório: uma versão que não sobe.
        sys.exit(f"versão {versao} com defeito proposital")
    app = criar_app(url_do_banco(), segredo("PAINEL_CHAVE"))

    @app.get("/vivo")
    def vivo():
        """O processo responde. Não olha o banco."""
        return {"status": "ok"}

    @app.get("/versao")
    def ver():
        return {"versao": versao}

    return app


def main() -> None:
    logging.config.dictConfig(LOGS)
    uvicorn.run(montar(), host="0.0.0.0", port=8024,
                log_config=LOGS, proxy_headers=False)


if __name__ == "__main__":
    main()
