# Testing

## Frontend Unit Tests

Frontend used Vitest for unit tests. Data is mocked for frontend tests.
```bash
cd frontend
npm install        # first time only
npm test           # vitest run — single pass, exits nonzero on failure
```

## Agent Verification

On top of unit tests, /verify-test-viewer is an agent skill for an agent driving its own test of the feature set using Chrome DevTools protocol.

## API (`api/`)

Backend uses pytest for unit tests. The unit tests integrate with Postgres.

Prerequisite — the database container must be healthy:

```bash
docker compose up -d db
docker inspect -f '{{.State.Health.Status}}' test-viewer-db   # → healthy
```

Run:

```bash
cd api
uv venv .venv && source .venv/bin/activate   # first time only
uv pip install -r requirements-dev.txt
python -m pytest tests -q
```

## Example uploads
Example uploads for uploading through the ui are available in example_uploads.
