# Atalhos do repositório. Os laboratórios ganham alvos próprios conforme os capítulos são escritos.
.PHONY: test up up-local down lab-07 lab-08 lab-09 lab-10 lab-11 lab-12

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
