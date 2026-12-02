# Spec 000 — Setup del proyecto

> Estado: **IMPLEMENTADA** (2026-12-02) · Fase: 0 · Depende de: `arquitectura.md`

## Objetivo

Dejar un esqueleto que **levanta con un comando, tiene tests en verde y CI**, sin lógica de negocio. Es la base sobre la que se construyen las demás specs.

## Historias

- Como desarrollador, quiero levantar todo con `make up` para empezar a trabajar sin pasos manuales.
- Como desarrollador, quiero `make test` para saber en segundos si algo se rompió.
- Como desarrollador, quiero ver la app en el navegador de la Mac, en modo iPhone, para validar el diseño mobile-first.

## Criterios de aceptación

### Infraestructura local
- **CA-01** `docker compose up` levanta 3 servicios: `db` (MySQL 8.4), `api` (FastAPI) y `web` (Vite). Ninguno termina con error.
- **CA-02** `db` tiene healthcheck, y `api` espera a que `db` esté sano antes de arrancar.
- **CA-03** Los datos de MySQL persisten en un volumen con nombre (`docker compose down` no los borra; `down -v` sí).
- **CA-04** Existe `.env.example` con todas las variables necesarias. `.env` está en `.gitignore`. No hay secretos en el repo.
- **CA-05** `privado/` está en `.gitignore`, y `git status` no muestra ningún archivo con datos reales (el repo es público).

### Backend
- **CA-06** `GET /api/v1/health` con MySQL arriba → `200` y `{"status": "ok", "db": "ok"}`.
- **CA-07** `GET /api/v1/health` con MySQL caído → `503` y `{"status": "degraded", "db": "error"}`. La API **no** se cae.
- **CA-08** `GET /docs` muestra el OpenAPI generado por FastAPI.
- **CA-09** La configuración se lee de variables de entorno (`Settings`). Si falta una obligatoria, la app no arranca y muestra un mensaje claro.
- **CA-10** Alembic está inicializado y `alembic upgrade head` corre sin error (todavía sin tablas de negocio).
- **CA-11** `ruff check` y `ruff format --check` pasan.

### Frontend
- **CA-12** La página inicial muestra el nombre de la app y el estado de la API, obtenido de `/api/v1/health`: "Conectado" en verde o "Sin conexión" en rojo.
- **CA-13** El layout es mobile-first: en un viewport de 390 px no hay scroll horizontal y el texto es legible sin zoom.
- **CA-14** Vite redirige `/api` al backend en desarrollo (mismo origen, sin CORS).
- **CA-15** `npm run lint` y `npm run build` pasan.

### Tests y CI
- **CA-16** Backend: tests de `health` (CA-06 con DB real, CA-07 con la DB simulada caída) usando pytest.
- **CA-17** Frontend: tests del componente de estado ("Conectado" / "Sin conexión" con la API simulada) usando Vitest.
- **CA-18** `make test` corre ambos conjuntos de tests.
- **CA-19** GitHub Actions ejecuta en cada push: lint + tests del backend (con un servicio MySQL) y lint + tests + build del frontend.

### Verificación visual (solo Mac)
- **CA-20** Con `make up`, `http://localhost:5173` abre en el navegador de la Mac y muestra "Conectado".
- **CA-21** En el modo de diseño adaptable (iPhone, 390 × 844), la página cumple CA-13.
- **CA-22** Los puertos de Docker se publican solo en `127.0.0.1`: la app no es accesible desde otros equipos de la red.

## Fuera de alcance
- Tablas de negocio (Spec 001).
- PWA instalable: manifest y service worker (Spec 005).
- Acceso desde el iPhone: se decide en la Fase 5 (Tailscale o despliegue anticipado en AWS).
- Autenticación (Spec 007).
- Despliegue en AWS (Fase 8).

## Definición de terminado
- Todos los CA verificados.
- `make test` en verde en local y en CI.
- `README.md` con: requisitos, `cp .env.example .env`, `make up`, `make test`.
- Primer commit en git y push a GitHub (si el usuario crea el repo remoto).
