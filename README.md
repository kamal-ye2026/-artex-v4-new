# ARTEX V4

ARTEX combines Art, Technology, Intelligence and Evolution into a modular operations platform.

## Architecture

- **Core V4** owns identity boundaries, configuration, persistence, API contracts, audit records and workflow state.
- **EAGLE** receives and validates explicitly authorized data/events.
- **INTELLIGENCE** analyzes submitted data and returns explainable findings.
- **TALONS** coordinates approved tasks and workflow transitions.
- **EVOLUTION** measures system performance and proposes reviewed improvements.

All engines are subordinate modules. The Core remains the source of truth. No covert collection, hidden tracking or unauthorized device access is implemented.

## Run locally

Python 3.11+ is recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `ARTEX_API_TOKEN` in `.env` to a long random secret, then run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `/docs` for the API documentation and `/health` for the public health check.

## API authentication

Operational API routes require:

```
Authorization: Bearer YOUR_ARTEX_API_TOKEN
```

Only `/health` and the root information endpoint are public. Do not commit `.env` or expose the token in public client-side code.

## Engines

| Engine | Responsibility |
|---|---|
| EAGLE | Authorized event intake and normalization |
| INTELLIGENCE | Analysis, anomaly indicators and recommendations |
| TALONS | Cases, tasks, approvals and completion tracking |
| EVOLUTION | Metrics and improvement proposals |

## Deployment

Build using the included Dockerfile. On Koyeb, configure:
- Builder: Dockerfile
- Port: 8000 (or the injected `PORT`)
- `ARTEX_API_TOKEN`: a long random secret
- `DATABASE_URL`: a managed PostgreSQL connection string, using the psycopg driver format when needed.

SQLite is suitable for local development, not recommended for a multi-instance production deployment. Use managed PostgreSQL for production.

## Initial scope

Core Foundation 0.1.0. This is a foundation release, not a claim of production certification. Configure secrets, managed database backups, HTTPS and monitoring before public production use.
