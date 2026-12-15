# syntax=docker/dockerfile:1
# Imagem da plataforma multiempresa (serviço, trabalhador da fila e
# migração do banco: o mesmo código, comandos diferentes). O contexto do build é a raiz
# do repositório, porque o projeto usa as bibliotecas dos
# capítulos. Quem constrói é o construir.sh.

# --- 1. Construção
FROM python:3.14-slim AS construcao
RUN --mount=type=secret,id=ca \
    if [ -f /run/secrets/ca ]; then \
      export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir uv==0.11.32
# A árvore fica igual à do repositório: as bibliotecas dos
# capítulos acham os dados (prompts/, aurora/) por caminho
# relativo ao próprio arquivo.
WORKDIR /app
COPY comum/python comum/python
COPY capitulos capitulos
COPY aurora aurora
COPY prompts prompts
COPY projetos/p4-central-atendimento projetos/p4-central-atendimento
COPY projetos/p5-assistente-erp projetos/p5-assistente-erp
COPY projetos/p6-plataforma-saas projetos/p6-plataforma-saas
WORKDIR /app/projetos/p6-plataforma-saas
RUN --mount=type=secret,id=ca \
    if [ -f /run/secrets/ca ]; then \
      export SSL_CERT_FILE=/run/secrets/ca; fi; \
    uv sync --frozen --no-dev

# --- 2. Execução: o ambiente pronto e o código, sem uv
FROM python:3.14-slim
ARG VERSAO=desenvolvimento
ARG PROMPT_VERSAO=1
ARG FALHA_PROPOSITAL=
LABEL org.opencontainers.image.version=$VERSAO \
      aurora.prompt=responder-empresa-v$PROMPT_VERSAO
RUN useradd --uid 10001 --no-create-home \
        --shell /usr/sbin/nologin aurora \
 && mkdir /dados && chown aurora /dados
COPY --from=construcao /app /app
ENV PATH=/app/projetos/p6-plataforma-saas/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    P6_DADOS=/dados \
    AURORA_VERSAO=$VERSAO \
    AURORA_PROMPT_VERSAO=$PROMPT_VERSAO \
    AURORA_FALHA_PROPOSITAL=$FALHA_PROPOSITAL
USER aurora
WORKDIR /app/projetos/p6-plataforma-saas
EXPOSE 8026
CMD ["python", "-m", "p6.servidor"]
