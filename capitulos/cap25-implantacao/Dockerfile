# syntax=docker/dockerfile:1
# Imagem do painel de custos (capítulo 24). O contexto do build
# é a pasta capitulos/, porque o painel e este laboratório são
# vizinhos. Quem constrói é o construir.sh.

# --- 1. Construção: instala as dependências num ambiente isolado
FROM python:3.14-slim AS construcao
# Rede corporativa com certificado próprio: passe-o como segredo
# de build (--secret id=ca,src=...). Ele não fica na imagem.
RUN --mount=type=secret,id=ca \
    if [ -f /run/secrets/ca ]; then \
      export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir uv==0.11.32
WORKDIR /app/capitulos
COPY cap24-custos cap24-custos
COPY cap25-implantacao/pyproject.toml \
     cap25-implantacao/uv.lock cap25-implantacao/
COPY cap25-implantacao/src cap25-implantacao/src
WORKDIR /app/capitulos/cap25-implantacao
RUN --mount=type=secret,id=ca \
    if [ -f /run/secrets/ca ]; then \
      export SSL_CERT_FILE=/run/secrets/ca; fi; \
    uv sync --frozen --no-dev --no-editable

# --- 2. Execução: só o ambiente pronto, sem uv, sem compilador
FROM python:3.14-slim
ARG VERSAO=desenvolvimento
ARG FALHA_PROPOSITAL=
LABEL org.opencontainers.image.version=$VERSAO
RUN useradd --uid 10001 --no-create-home \
        --shell /usr/sbin/nologin aurora
COPY --from=construcao /app/capitulos/cap25-implantacao/.venv \
     /app/.venv
COPY cap24-custos/dados /app/dados
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CAP24_DADOS=/app/dados \
    AURORA_VERSAO=$VERSAO \
    AURORA_FALHA_PROPOSITAL=$FALHA_PROPOSITAL
USER aurora
EXPOSE 8024
CMD ["python", "-m", "cap25.servidor"]
