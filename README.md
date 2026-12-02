# Finanzas Personales

App web personal (PWA, mobile-first) para analizar los gastos de una tarjeta de crédito ¿en qué se va el sueldo? La app solo consulta; los datos se cargan desde la terminal.

**Stack:** FastAPI · SQLAlchemy · Alembic · MySQL 8.4 · React + TypeScript + Vite · Docker Compose · AWS (planificado)

Metodología: *spec-driven* ligero → cada fase tiene su spec en [`docs/specs/`](docs/specs/), se aprueba, se escriben los tests y luego el código.
Arquitectura: [`docs/arquitectura.md`](docs/arquitectura.md) · Diagramas: [`docs/diagramas/`](docs/diagramas/)

## Requisitos

- Docker Desktop
- [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- Node.js 22+ y npm

## Primeros pasos

```bash
cp .env.example .env      # y cambia las contraseñas
make up                   # levanta db + api + web
```

- Web: http://localhost:5173
- API (OpenAPI): http://localhost:8000/docs

Los puertos solo escuchan en `127.0.0.1`: la app no es accesible desde otros equipos de la red.

## Comandos

| Comando | Qué hace |
|---|---|
| `make up` / `make down` | Levanta / detiene los contenedores (los datos de MySQL persisten) |
| `make test` | Tests de backend (unit + integración, requiere `make up`) y frontend |
| `make lint` | ruff + oxlint |
| `make migrate` | `alembic upgrade head` |
| `make logs` | Logs de los contenedores |

## Privacidad

Este repo es público. Los datos reales (capturas, estados de cuenta, análisis) viven en `privado/`, que está en `.gitignore` y **nunca** se sube. Los tests usan datos sintéticos.
