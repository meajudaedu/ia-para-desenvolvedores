# Atalhos do repositório. Os laboratórios ganham alvos próprios conforme os capítulos são escritos.
.PHONY: test up up-local down lab-07 lab-08 lab-09 lab-10 lab-11 lab-12 lab-13 lab-14 lab-15 lab-16 lab-17 lab-18 lab-19 lab-20 lab-21 lab-22 lab-23 lab-24 lab-25 lab-26 proj-1 proj-2 proj-3 proj-4 proj-5 proj-6

test:
	cd comum/python && uv run pytest -q

up:
	docker compose up -d postgres

up-local:
	docker compose --profile local up -d

down:
	docker compose --profile local --profile automacao down

lab-07:
	cd capitulos/cap07-prompt-engineering && uv run pytest -q && uv run python -m cap07.trava

lab-08:
	cd capitulos/cap08-context-engineering && uv run pytest -q

lab-09:
	cd capitulos/cap09-apis && uv run pytest -q

lab-10:
	cd capitulos/cap10-respostas-estruturadas && uv run pytest -q

lab-11:
	cd capitulos/cap11-tool-calling && uv run pytest -q

lab-12:
	cd capitulos/cap12-multimodal && uv run pytest -q

lab-13:
	cd capitulos/cap13-embeddings && uv run pytest -q

lab-14:
	cd capitulos/cap14-rag && uv run pytest -q

lab-15:
	cd capitulos/cap15-fine-tuning && uv run pytest -q

lab-16:
	cd capitulos/cap16-workflows && uv run pytest -q && uv run python -m cap16.avaliar

lab-17:
	cd capitulos/cap17-agentes && uv run pytest -q && uv run python -m cap17.atender --chamado email

lab-18:
	cd capitulos/cap18-frameworks && uv run pytest -q && uv run python -m cap18.atender --versao langgraph --chamado credito

lab-19:
	cd capitulos/cap19-mcp && uv run pytest -q

lab-20:
	cd capitulos/cap20-multiagentes && uv run pytest -q && uv run python -m cap20.equipe --demanda D-42

lab-21:
	cd capitulos/cap21-arquitetura && uv run pytest -q && uv run python -m cap21.trocar && uv run python -m cap21.falhas

lab-22:
	cd capitulos/cap22-avaliacao && uv run pytest -q && uv run python -m cap22.avaliar --versao 2 --detalhes

lab-23:
	cd capitulos/cap23-seguranca && uv run pytest -q && uv run python -m cap23.atacar --detalhes

# O painel lê DATABASE_URL do .env (rode "make up" antes).
lab-24:
	cd capitulos/cap24-custos && set -a && . ../../.env && set +a && \
	uv run pytest -q && uv run python -m cap24.simular && \
	uv run python -m cap24.relatorio

lab-25:
	cd capitulos/cap25-implantacao && ./criar-segredos.sh && \
	uv run pytest -q

# Capítulo 26: confere a proposta de exemplo e o custo dela.
lab-26:
	cd capitulos/cap26-carreira && uv run pytest -q && \
	uv run python -m cap26.custo exemplo/ipe/volumes.toml && \
	uv run python -m cap26.conferir exemplo/ipe/proposta.md

# Projetos da Parte VIII: testes, avaliação e custo de cada um.
proj-1:
	cd projetos/p1-assistente-dev && uv run pytest -q && \
	uv run python -m p1.avaliar && uv run python -m p1.custo

proj-2:
	cd projetos/p2-extrator-documentos && uv run pytest -q && \
	uv run python -m p2.avaliar && uv run python -m p2.custo

proj-3:
	cd projetos/p3-chatbot-documentacao && uv run pytest -q && \
	uv run python -m p3.avaliar && uv run python -m p3.custo

proj-4:
	cd projetos/p4-central-atendimento && uv run pytest -q && \
	uv run python -m p4.avaliar && uv run python -m p4.custo

proj-5:
	cd projetos/p5-assistente-erp && uv run pytest -q && \
	uv run python -m p5.avaliar && uv run python -m p5.custo

# O ensaio com Docker (ensaio.sh) fica fora: ele sobe containers.
proj-6:
	cd projetos/p6-plataforma-saas && set -a && . ../../.env && set +a && \
	uv run pytest -q && \
	uv run python -m p6.portao --versao 1 && \
	uv run python -m p6.avaliar && uv run python -m p6.simular && \
	uv run python -m p6.custo
