<h1 align="center">LabFlow</h1>

<p align="center">
  Lab result validation and counter-queue analytics for diagnostic labs.<br>
  FastAPI, Pydantic and PostgreSQL on the backend, React on the front.
</p>

<p align="center">
  <a href="https://github.com/Saikot313/labflow/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Saikot313/labflow/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-52%20passing-3b7a4b">
</p>

<p align="center">
  <img src="screenshots/Overview.png" alt="LabFlow overview dashboard" width="900">
</p>

> LabFlow is a learning project that models the core workflows of a Laboratory Information System (LIS) and a Queue Management System (QMS). All data is synthetic, and reference ranges are illustrative. It is not for clinical use.

## Contents

- [What it does](#what-it-does)
- [Screenshots](#screenshots)
- [How a result is checked](#how-a-result-is-checked)
- [Architecture](#architecture)
- [Roles](#roles)
- [Run it](#run-it)
- [Tests and CI](#tests-and-ci)
- [API overview](#api-overview)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Design notes and limits](#design-notes-and-limits)
- [Roadmap](#roadmap)

## What it does

- **Result validation.** Every lab result is checked against a reference range and the expected unit, then flagged as `NORMAL`, `LOW`, `HIGH`, `CRITICAL` or `REVIEW`.
- **Delta check.** A value that is still inside the reference range but changed sharply from the patient's previous result is sent to `REVIEW`.
- **Live entry form.** While a technician types, the form shows the flag the result will get, a range gauge with the previous value marked on it, and the change since the last result.
- **Counter queues.** Digital tokens per counter (issue, call, complete), with live stats for waiting, served and average times.
- **Wait estimate.** The expected wait for a newly issued token, based on recent service times.
- **Access control.** JWT login with three roles: admin, technician and doctor.
- **Overview dashboard.** Queue tiles, flag distribution, per-counter load and a list of results that need attention. Light and dark themes.

## Screenshots

<table>
  <tr>
    <td><img src="screenshots/New_result.png" alt="New result form with live flag preview"><br><sub>Live flag preview and range gauge</sub></td>
    <td><img src="screenshots/delta-check.png" alt="Delta check on a result inside the range"><br><sub>Delta check on an in-range result</sub></td>
  </tr>
  <tr>
    <td><img src="screenshots/queue.png" alt="Queue page"><br><sub>Counter queue with wait estimate</sub></td>
    <td><img src="screenshots/results.png" alt="Results table"><br><sub>Results with flags and notes</sub></td>
  </tr>
  <tr>
    <td><img src="screenshots/Login_Page.png" alt="Login page"><br><sub>Login</sub></td>
    <td><img src="screenshots/api-docs.png" alt="Swagger API docs"><br><sub>Interactive API docs at /docs</sub></td>
  </tr>
</table>

## How a result is checked

| Flag | Meaning |
|---|---|
| `NORMAL` | Inside the reference range, no sudden change |
| `LOW` / `HIGH` | Outside the reference range |
| `CRITICAL` | At or beyond the critical limit, a clinician should be told immediately |
| `REVIEW` | Wrong unit, unknown test code, or a sudden change since the previous result |

Illustrative limits used by the demo:

| Test | Reference range | Critical below / above | Delta limit |
|---|---|---|---|
| HGB (g/dL) | 12.0 to 17.5 | 7.0 / 20.0 | 20% |
| WBC (10^3/uL) | 4.0 to 11.0 | 2.0 / 30.0 | 50% |
| PLT (10^3/uL) | 150 to 450 | 50 / 1000 | 40% |
| GLU (mg/dL) | 70 to 100 | 40 / 400 | 40% |
| CREA (mg/dL) | 0.6 to 1.3 | 0.2 / 10 | 50% |

Example: a patient's hemoglobin goes from 16.0 to 12.5 g/dL. Both values are normal, but the 21.9% drop is above the 20% delta limit, so the new result is flagged `REVIEW` with a note explaining why.

## Architecture

```mermaid
flowchart LR
    UI[React dashboard] -->|JWT, JSON over HTTP| API[FastAPI]
    API --> AUTH[Auth and roles]
    API --> SVC[Result service]
    SVC --> VAL[Range and unit checks]
    SVC --> DELTA[Delta check]
    API --> EST[Wait estimator]
    API --> DB[(PostgreSQL)]
    MIG[Alembic migrations] --> DB
```

Pydantic schemas validate every request and response. The result service owns the flagging logic, so the API and the demo seeder share the same code path.

## Roles

| Role | View results and queue | Enter results, run the queue | Create users |
|---|---|---|---|
| doctor | yes | no | no |
| technician | yes | yes | no |
| admin | yes | yes | yes |

## Run it

### Option 1: Docker for the database and API, npm for the UI

```bash
docker compose up --build
docker compose exec backend python -m app.seed
```

```bash
cd frontend
npm install
npm run dev
```

API: http://localhost:8000 (docs at `/docs`). UI: http://localhost:5173. Migrations run automatically when the backend container starts.

### Option 2: Everything on your machine

```bash
docker compose up -d db
cd backend
python -m venv .venv
```

Activate the environment (`source .venv/bin/activate` on macOS and Linux, `.venv\Scripts\Activate.ps1` on Windows PowerShell), then:

```bash
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Run the frontend as shown above.

### Demo accounts

| Username | Role |
|---|---|
| `admin` | admin |
| `tech1` | technician |
| `doctor1` | doctor |

All three use the password `labflow-demo`. Change `SECRET_KEY` and the seed password before using this anywhere real.

## Tests and CI

The suite has 52 tests covering validation rules, delta checks, the queue lifecycle, the wait estimator, authentication and role permissions. Tests run against a separate `labflow_test` database, so development data is never touched.

```bash
docker compose exec db psql -U labflow -c "CREATE DATABASE labflow_test;"
cd backend
pytest -q
```

<details>
<summary>What GitHub Actions runs on every push</summary>

- Backend tests against a PostgreSQL service container
- Alembic migrations applied to a fresh database
- Docker image build for the backend
- Production build of the React app

</details>

## API overview

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/auth/login` | public | Returns a JWT and the user |
| GET | `/auth/me` | signed in | Current user |
| POST | `/auth/users` | admin | Create a user |
| GET | `/tests` | public | Test catalogue with ranges and limits |
| POST | `/lab-results` | technician, admin | Validate and store a result |
| GET | `/lab-results` | signed in | List with `flag` and `patient_code` filters |
| GET | `/patients/{code}/trend` | signed in | One test for one patient, oldest first |
| POST | `/queue/tokens` | technician, admin | Issue a token |
| POST | `/queue/tokens/{id}/call` | technician, admin | Call a waiting token |
| POST | `/queue/tokens/{id}/complete` | technician, admin | Finish a called token |
| GET | `/analytics/queue` | signed in | Per-counter statistics |
| GET | `/queue/estimate` | signed in | Wait estimate for a counter |

<details>
<summary>Example request</summary>

```bash
curl -X POST http://localhost:8000/lab-results \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"patient_code": "PT-1001", "test_code": "hgb", "value": 6.5, "unit": "g/dL"}'
```

The response contains `"flag": "CRITICAL"` and an `issues` list explaining why.

</details>

## Configuration

| Variable | Used by | Default |
|---|---|---|
| `DATABASE_URL` | backend | local PostgreSQL on port 5432 |
| `SECRET_KEY` | backend | a development key, replace it |
| `SEED_PASSWORD` | seeder | `labflow-demo` |
| `VITE_API_URL` | frontend | `http://localhost:8000` |

## Project structure

```
labflow/
  backend/
    app/            API, models, schemas, auth, validation, estimator, seeder
    migrations/     Alembic migrations
    tests/          pytest suite
  frontend/
    src/            React app (overview, queue, results, entry form)
  screenshots/      README images
  docker-compose.yml
  .github/workflows/ci.yml
```

## Design notes and limits

- The wait estimate uses an exponentially weighted average of recent service times. It assumes one token is served at a time per counter and shows nothing until three tokens have been completed.
- Results are never edited in place. A correction is a new result, which keeps the history that the delta check relies on.
- Schema changes go through Alembic migrations, and CI applies them to an empty database.
- Real lab systems also receive results straight from analyzers, keep audit trails and integrate with hospital systems. This project does not.

## Roadmap

- [ ] HL7 message import to simulate analyzer results
- [ ] Audit log for every change
- [ ] Waiting-room display screen for called tokens
- [ ] Printable lab report

## Author

Built by [Md. Sakender Saikot](https://github.com/Saikot313).