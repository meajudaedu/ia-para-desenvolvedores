# Ambiente de desenvolvimento

## Primeiro dia
Instale Git, Docker, uv e Node.js. Clone o repositório, copie `.env.example` para `.env` e rode `make up`, que sobe o PostgreSQL com os dados fictícios da Aurora. O README de cada pasta diz como rodar os testes daquela parte.

## Problemas comuns
Se o `make up` falhar com a porta 5432 ocupada, há outro PostgreSQL rodando na máquina: pare o serviço local ou mude a porta no `compose.yaml`. Se os testes reclamarem de variável de ambiente, confira o `.env`. Se o banco subir vazio, apague o volume com `make down` seguido de `docker volume rm` e suba de novo, porque os scripts de carga só rodam na primeira vez.

## Ferramentas de IA no desenvolvimento
Assistentes de programação podem ser usados no código da Aurora com o arquivo de regras do projeto. Não cole dados de clientes, segredos nem trechos do banco de produção em ferramentas externas.
