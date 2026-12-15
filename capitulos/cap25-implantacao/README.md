# Capítulo 25 — Implantação e operação

**Laboratório 25:** o painel do capítulo 24 em produção com
containers. Imagem em dois estágios, sem root e sem segredo;
segredos só por arquivo; Compose com banco fora da rede externa,
container só leitura e verificação de saúde; implantação que volta
sozinha para a versão anterior quando a nova falha; backup e
restauração num banco separado.

```bash
uv sync
./criar-segredos.sh
uv run pytest -q              # 12 testes; 2 sobem containers
./implantar.sh v1
VERSAO=v1 docker compose run --rm painel python -m cap25.semear
curl -s localhost:8024/versao
./implantar.sh v2
BUILD_OPCOES="--build-arg FALHA_PROPOSITAL=1" ./construir.sh v3
ESPERA=30 ./implantar.sh v3   # falha e volta para a v2
./reverter.sh                 # volta para a v1
./backup.sh
./restaurar.sh backups/<arquivo>.dump
```

Testado com Docker Engine 29.10.1 e Docker Compose 5.8.1. Em rede
com certificado próprio, passe-o ao build:
`export BUILD_OPCOES="--secret id=ca,src=/caminho/ca.crt"`.

As pastas `segredos/`, `estado/` e `backups/` ficam fora do Git.
Para desmontar: `VERSAO=v1 docker compose down -v`.

- `Dockerfile` e `Dockerfile.dockerignore`: a imagem (contexto é a
  pasta `capitulos/`).
- `compose.yaml`: banco e painel, segredos e endurecimento.
- `implantar.sh`, `reverter.sh`, `construir.sh`: implantação.
- `backup.sh`, `restaurar.sh`: cópia e restauração testada.
- `src/cap25/config.py`: segredos só por arquivo.
- `src/cap25/servidor.py`: entrada do container e logs em JSON.

As respostas dos exercícios estão em `solucoes/`.
