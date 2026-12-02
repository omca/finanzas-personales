.PHONY: help up down logs test test-back test-front lint migrate db-test revisar cargar

help:            ## Muestra esta ayuda
	@grep -E '^[a-z-]+:.*## ' Makefile | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

up:              ## Levanta db + api + web
	docker compose up -d --build
	@echo "API:  http://localhost:8000/docs"
	@echo "Web:  http://localhost:5173"

down:            ## Detiene los contenedores (conserva los datos)
	docker compose down

logs:            ## Muestra los logs
	docker compose logs -f

migrate:         ## Aplica migraciones de Alembic
	docker compose exec api alembic upgrade head

db-test:         ## Crea la base de datos de tests (si el volumen ya existía)
	docker compose exec -T db sh /docker-entrypoint-initdb.d/01-db-test.sh

revisar:         ## Muestra qué se cargaría: make revisar ARCHIVO=privado/cargas/x.json
	cd backend && uv run --env-file ../.env python -m app.carga revisar "$(abspath $(ARCHIVO))"

cargar:          ## Respalda y guarda: make cargar ARCHIVO=privado/cargas/x.json
	cd backend && uv run --env-file ../.env python -m app.carga cargar "$(abspath $(ARCHIVO))"

test: test-back test-front  ## Corre todos los tests

test-back:       ## Tests del backend (requiere `make up` para los de integración)
	cd backend && uv run --env-file ../.env pytest -q

test-front:      ## Tests del frontend
	cd frontend && npm test -- --run

lint:            ## Lint de backend y frontend
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd frontend && npm run lint
