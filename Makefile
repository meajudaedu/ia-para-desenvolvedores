# Atalhos do repositório. Os laboratórios ganham alvos próprios conforme os capítulos são escritos.
.PHONY: test up up-local down lab-07 lab-08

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
