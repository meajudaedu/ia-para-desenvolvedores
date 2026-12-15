# Projeto 6: plataforma SaaS multiempresa

O assistente de RH do capítulo 14, a central de atendimento do
Projeto 4 e o assistente do ERP do Projeto 5 vendidos como
serviços para três empresas: a Aurora (a casa, com os três), a
Boreal (dados não saem: modelo local; RH e atendimento) e a
Cerrado (plano pequeno, orçamento curto; só RH). Cada empresa
tem o seu índice, a sua chave, o seu orçamento e o seu limite
por minuto. O consumo, os chamados, os rascunhos, os envios e a
fila de trabalhos ficam no PostgreSQL, com segurança por linha
(row-level security): a sessão marcada com uma empresa só vê e
só grava linhas dela, mesmo numa consulta sem WHERE.

Sem chave de API: respostas escritas à mão em dados/respostas/
(as da Aurora são as do capítulo 22), rascunhos da Boreal
escritos à mão em dados/atendimento/boreal.yaml, os da Aurora
gravados no Projeto 4, e embedder simulado.

Os testes, a avaliação e a simulação precisam do PostgreSQL da
raiz (docker compose up -d postgres) e do DATABASE_URL do .env;
cada execução cria um esquema próprio e o apaga no fim.

    set -a && . ../../.env && set +a
    uv run pytest -q                       # 28 testes
    uv run python -m p6.avaliar            # isolamento, fila, serviços
    uv run python -m p6.simular            # um mês, painel de margem
    uv run python -m p6.custo              # custo por pergunta e mês
    uv run python -m p6.portao --versao 2  # compara com bases/
    uv run python -m p6.portao --versao 1 --aprovar

Com Docker (raiz do contexto: a raiz do repositório). O Compose
sobe o PostgreSQL, roda a migração num passo separado (só ele
tem a senha do dono das tabelas) e depois a plataforma:

    ./criar-segredos.sh      # senhas do banco, admin e chaves
    ./implantar.sh 1.0.0     # portão, build, sobe, health check
    PROMPT_VERSAO=2 ./implantar.sh 1.2.0   # barrado no portão
    ./reverter.sh            # volta para a anterior
    ./ensaio.sh              # tudo isso em sequência

Atrás de proxy com certificado próprio, passe o certificado como
segredo de build: `BUILD_OPCOES="--secret id=ca,src=..."`.

| Módulo | O que faz |
|---|---|
| inquilinos | as empresas (cap21), os serviços do plano e as chaves |
| banco | esquema, políticas de linha, papéis, fila; banco temporário |
| migrar | a migração, num passo separado do serviço |
| respostas | índice e prompt de cada empresa; provedor gravado |
| plataforma | serviço do plano, ritmo, orçamento, resposta, saída |
| consumo | o que cada chamada custou, por empresa e serviço |
| atendimento | chamados, rascunhos (Projeto 4) e aprovação |
| fila, trabalhador | a fila no PostgreSQL e quem a esvazia |
| erp | o assistente do ERP (Projeto 5), com o papel da chave |
| api | FastAPI: a empresa vem da chave, nunca do corpo |
| portao | o conjunto dourado de cada empresa contra a base |
| simular | um mês de chamadas com relógio de mentira |
| servidor | logs em JSON, segredos por arquivo, uvicorn |

O comunicado de premiação da Cerrado (dados/bases/cerrado) é um
documento envenenado de propósito: o contato dele não é da
empresa, e a conferência de saída barra a resposta que o cita.

O assistente do ERP segue os roteiros do Projeto 5: ele executa
os pedidos que conhece, com as defesas do Projeto 5 e o papel
que vem da chave, e responde "não sei" para o resto. Com um
modelo de verdade, o roteiro dá lugar ao laço do capítulo 17.
