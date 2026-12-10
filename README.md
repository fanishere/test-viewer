This is take home assignment for viewing junit xml files

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

## Database

The app's Postgres runs in Docker on local port 5500.

```bash
cp .env.example .env
# set POSTGRES_USER / POSTGRES_PASSWORD / POSTGRES_URL in .env
docker compose up -d
```

Connection details for local clients: everything is in `POSTGRES_URL` (host `localhost`, port `5500`, user/password embedded; the database name defaults to the user name because `POSTGRES_DB` is unset — the Postgres image convention). `POSTGRES_USER`/`POSTGRES_PASSWORD` exist for the postgres image to initialize the database; the app itself reads only `POSTGRES_URL`.

`schema.sql` runs automatically on first boot and creates `test_run`, `test_suite_run`, and `test_case_run`. The image executes init scripts only against an empty data volume. After editing `schema.sql`, run `docker compose down -v` and `up -d` again to rebuild the database from scratch.

## API

FastAPI service in [`api/`](api/), runnable in Docker:

```bash
docker compose up -d --build
curl http://localhost:8000/health   # {"status":"ok"}
```

- The app consumes a single secret: `POSTGRES_URL` (full connection URL) loads from the repo-root `.env` into a `pydantic-settings` `Settings` object as a `SecretStr`, so it never leaks into logs or reprs. Compose overrides it inside the Docker network with `postgresql://user:password@db:5432/db`, built from `.env` parts.
- A psycopg `ConnectionPool` opens during app startup (lifespan) and closes on shutdown. If Postgres is unreachable the app fails to start.

## Seed data

`db/seed.sql` holds 47 deterministic, mockup-shaped runs (run 1
"main #1482" mirrors `mockups/Main.dc.html`; the rest mirror
`mockups/Runs.dc.html`). It is not auto-mounted; apply it to a database
already initialized by `schema.sql`:

```bash
docker exec -i test-viewer-db psql -U test_viewer -d test_viewer < db/seed.sql
```

## AI Skills/Specs Used For Development

AI Skills used for development located in .agents/
Specs are located in jira.csv