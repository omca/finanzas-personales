# Arquitectura — Finanzas Personales

> Estado: **BORRADOR v0.1** · Fecha: 2026-12-01 · Complementa la visión y el modelo de datos (documentos privados, fuera del repo)

## 1. Vista general

Diagrama editable: [`diagramas/arquitectura.drawio`](diagramas/arquitectura.drawio), con dos páginas: AWS y Local.

![AWS](diagramas/arquitectura-aws.png)

```
              iPhone (PWA instalada) / navegador de escritorio
                                │ HTTPS
                       ┌────────▼────────┐
                       │   CloudFront    │  un solo dominio → sin CORS
                       └───┬─────────┬───┘
                 /*        │         │   /api/*
             ┌─────────────▼──┐   ┌──▼──────────────────┐
             │ S3 (React SPA) │   │ FastAPI (contenedor) │──► API de Claude
             └────────────────┘   └──────────┬───────────┘   (extracción y categorización)
                                             │ subred privada
                                      ┌──────▼──────┐
                                      │ RDS MySQL 8 │
                                      └─────────────┘
```

- Un solo dominio: CloudFront sirve el front y redirige `/api/*` al backend, así el front y la API comparten origen.
- Las imágenes viajan en el request, se procesan en memoria y **no se persisten**.

## 2. Stack

Las versiones exactas se fijan en los lockfiles (`uv.lock`, `package-lock.json`) al crear el repo en la Fase 0, con la última estable disponible.

| Capa | Tecnología | Por qué |
|---|---|---|
| Lenguaje backend | Python 3.12+ | |
| Gestor de deps | **uv** | rápido, con lockfile reproducible |
| API | FastAPI + Pydantic v2 | OpenAPI automático = contrato con el front |
| Config | pydantic-settings | lee el `.env`; en AWS, variables inyectadas desde Secrets Manager |
| ORM / migraciones | SQLAlchemy 2 (sync) + Alembic | |
| Driver MySQL | PyMySQL | puro Python, sin compilar |
| IA | SDK `anthropic` (Claude, visión) | extracción de capturas y estado de cuenta |
| Tests backend | pytest + httpx (TestClient) | |
| Lint backend | ruff | lint y formato en una sola herramienta |
| Base de datos | MySQL 8.4 LTS | |
| Front | React + TypeScript + Vite | |
| PWA | vite-plugin-pwa | manifest + service worker |
| Estilos | Tailwind CSS | mobile-first sencillo |
| Datos en front | TanStack Query | caché y estados de carga |
| Gráficos | Recharts | |
| Tests front | Vitest + React Testing Library | |
| Lint front | oxlint (incluido por la plantilla de Vite) | |
| Runtime front | Node 22 LTS o superior | |
| Local | Docker Compose | |
| CI | GitHub Actions | |

## 3. Estructura del repo

```
FinanzasPersonales/
├── docs/                    vision, modelo-datos, arquitectura, specs/
├── privado/                 datos reales (capturas, análisis) → en .gitignore, NUNCA se sube
├── backend/
│   ├── app/
│   │   ├── main.py          crea la app y monta los routers
│   │   ├── core/config.py   Settings (pydantic-settings)
│   │   ├── db/session.py    engine + get_db
│   │   ├── api/v1/          routers por recurso (health, movimientos…)
│   │   ├── models/          SQLAlchemy
│   │   ├── schemas/         Pydantic
│   │   └── services/        lógica (normalización, dedup, conciliación, IA)
│   ├── alembic/
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/     contra MySQL real (Docker)
│   │   └── fixtures/        datos anonimizados
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/             cliente HTTP
│   │   ├── pages/
│   │   ├── components/
│   │   └── test/
│   ├── package.json
│   └── Dockerfile           solo para desarrollo local
├── docker-compose.yml
├── .env.example
├── Makefile                 make up / down / test / lint
└── .github/workflows/ci.yml
```

## 4. Convenciones de la API

- Prefijo: `/api/v1`.
- Nombres de recursos en español y plural: `/api/v1/movimientos`, `/api/v1/cargas`.
- Montos: se serializan como **string decimal** (`"125.50"`) para no perder precisión en JS.
- Fechas: ISO-8601 (`2026-11-10`).
- Errores: `{"detail": "...", "code": "MOVIMIENTO_NO_ENCONTRADO"}`.
- Autenticación: Fase 7 (mientras tanto, solo uso local).

## 5. Entornos

| | Local | AWS (Fase 8) |
|---|---|---|
| Front | Vite dev server `:5173` | S3 + CloudFront |
| API | uvicorn `--reload` `:8000` | contenedor (ver §6) |
| DB | MySQL en Docker `:3306` | RDS `db.t4g.micro` en subred privada |
| Secretos | `.env` (no versionado) | Secrets Manager |
| Dónde se prueba | **Solo en la Mac** (navegador en modo iPhone, 390 px) | iPhone con la PWA instalada, usando la URL pública de CloudFront con login |

### 5.1 Acceso desde el iPhone antes de AWS (se decide en la Fase 5)

Hasta la Fase 4 se prueba solo en la Mac. Si en la Fase 5 se quiere usar el iPhone real antes de desplegar, hay dos opciones:
- **A. Tailscale** (detalle abajo).
- **B. Adelantar el login y el despliegue a AWS.**

**Opción A: Tailscale.** Es una VPN privada (WireGuard) con plan personal gratuito:

- La Mac y el iPhone entran a la misma *tailnet*. El iPhone llega a la Mac desde **cualquier red** (4G, otra Wi-Fi).
- **No se expone nada a internet**: solo los dispositivos de la tailnet ven la app. Esto importa porque, en desarrollo, la app todavía no tiene login (Fase 7) y maneja datos financieros.
- `tailscale serve` publica el puerto `5173` con **HTTPS y certificado válido** en `https://<mac>.<tailnet>.ts.net`. Así la PWA se puede instalar desde la Fase 5.
- Requisito: la Mac encendida, con Docker y Tailscale corriendo.
- Se descartan los túneles públicos (ngrok, Cloudflare Quick Tunnel): exponen la app sin autenticación.

Cuando la app esté en AWS (Fase 8), ya no hace falta Tailscale: basta con internet. Por eso la **autenticación (Fase 7) va antes** del despliegue.

## 6. Hosting del backend (se decide en la Fase 8)

| Opción | Pros | Contras |
|---|---|---|
| **AWS App Runner** | El más simple: contenedor → URL HTTPS | Verificar disponibilidad y estado del servicio al momento de desplegar |
| **ECS Fargate + ALB** | Estándar y flexible | El ALB tiene un costo fijo mensual |
| **Lambda + Mangum** (Function URL) | Pago por uso, casi gratis con 1 usuario | Arranque en frío; la extracción con IA puede tardar decenas de segundos |

En los tres casos el código es el mismo: una imagen Docker de FastAPI. Por eso la decisión puede esperar.

## 7. Seguridad (base)

- **El repo es público.** `.env` y `privado/` (capturas, estados de cuenta, análisis y fixtures con datos reales) van en `.gitignore`.
- RDS sin acceso público.
- La API key de Claude solo existe en el backend.
- En las cargas se validan tipo y tamaño de archivo (solo PNG, JPG y HEIC; tamaño máximo a definir en la spec 002).
