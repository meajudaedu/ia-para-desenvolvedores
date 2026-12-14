# Atalhos do repositório. Os laboratórios ganham alvos próprios conforme os capítulos são escritos.
.PHONY: test up up-local down

test:
	cd comum/python && uv run pytest -q

up:
	docker compose up -d postgres

up-local:
	docker compose --profile local up -d

down:
	docker compose --profile local --profile automacao down
