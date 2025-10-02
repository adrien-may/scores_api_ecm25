# Scores API

A tiny FastAPI microservice to store and query Space Invaders scores.

## Features

- Create score entries (player, score, level)
- List scores (default top 50)
- Get top N scores
- Get scores for a specific player
- Basic aggregate stats (count, max, average)
- Async SQLAlchemy 2.0, pluggable DB URL (SQLite by default, Postgres ready)
- CORS configurable via env (`SCORES_CORS_ORIGINS`)
- Alembic migrations scaffolded

## Endpoints

```text
POST   /scores               create a score
GET    /scores               list scores (desc score)
GET    /scores/top/{n}       top N scores (1-100)
GET    /scores/player/{id}   all scores for a player
GET    /stats                aggregate stats
```

## Running (SQLite default)

```bash
# hypothesis: uv is already installed
# hypothesis 2: db is ready and migrations have been executed
uv sync
uv run fastapi dev src/main.py
```

## Environment

Copy `.env.example` to `.env` and adjust:

```env
SCORES_DATABASE_URL=sqlite+aiosqlite:///./scores.db
# or for Postgres:
# SCORES_DATABASE_URL=postgresql+asyncpg://user:password@localhost:5433/scores_db
```

## Example curl

```bash
curl -X POST localhost:8000/scores -H 'Content-Type: application/json' \
  -d '{"player":"alice","score":12345,"level":4}'
```

## Testing

(You can add tests under `tests/` using pytest + httpx.)

## Migrations

Generate a new revision (after editing models):

```bash
alembic revision -m "add something" --autogenerate
```

Apply migrations:

```bash
alembic upgrade head
```

Downgrade:

```bash
alembic downgrade -1
```

## CORS

Configure allowed origins (comma-separated) and credentials:

```env
SCORES_CORS_ORIGINS=https://example.com,https://game.local
SCORES_CORS_ALLOW_CREDENTIALS=true
```
