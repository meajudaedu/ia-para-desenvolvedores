# Projeto 6: plataforma SaaS multiempresa

O assistente de RH do capítulo 14 vendido para três empresas:
a Aurora (a casa), a Boreal (dados não saem: modelo local) e a
Cerrado (plano pequeno, orçamento curto). Cada empresa tem o seu
índice, a sua chave, o seu orçamento e o seu limite por minuto.
Sem chave de API: respostas escritas à mão em dados/respostas/
(as da Aurora são as do capítulo 22) e embedder simulado.

    uv run pytest -q                       # 17 testes
    uv run python -m p6.avaliar            # isolamento, controles
    uv run python -m p6.simular            # um mês, painel de margem
    uv run python -m p6.custo              # custo por pergunta e mês
    uv run python -m p6.portao --versao 2  # compara com bases/
    uv run python -m p6.portao --versao 1 --aprovar

Com Docker (raiz do contexto: a raiz do repositório):

    ./criar-segredos.sh      # chave de admin e uma por empresa
    ./implantar.sh 1.0.0     # portão, build, sobe, health check
    PROMPT_VERSAO=2 ./implantar.sh 1.2.0   # barrado no portão
    ./reverter.sh            # volta para a anterior
    ./ensaio.sh              # tudo isso em sequência

Atrás de proxy com certificado próprio, passe o certificado como
segredo de build: `BUILD_OPCOES="--secret id=ca,src=..."`.

| Módulo | O que faz |
|---|---|
| inquilinos | as empresas (cap21) e as chaves de API por hash |
| respostas | índice e prompt de cada empresa; provedor gravado |
| plataforma | ritmo, orçamento, resposta, saída, consumo |
| consumo | o que cada pergunta custou, por empresa (SQLite) |
| api | FastAPI: a empresa vem da chave, nunca do corpo |
| portao | o conjunto dourado de cada empresa contra a base |
| simular | um mês de perguntas com relógio de mentira |
| servidor | logs em JSON, segredos por arquivo, uvicorn |

O comunicado de premiação da Cerrado (dados/bases/cerrado) é um
documento envenenado de propósito: o contato dele não é da
empresa, e a conferência de saída barra a resposta que o cita.
