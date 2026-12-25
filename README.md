# SmartLogi SDMS

SmartLogi SDMS is a FastAPI backend for managing parcel delivery, tracking, and delivery history.

## Tech stack

FastAPI · Pydantic 2 · SQLAlchemy 2 · PostgreSQL · Alembic · httpx · pydantic-settings

## Architecture

The codebase uses feature-based modules under `app/modules/`. Each module follows
`Router -> Service -> Repository -> DB`; `mapper.py` converts database records
to API response schemas. Services own business rules, repositories own database
queries and transactions, and routers handle HTTP and dependencies.

### French-to-English field mapping

| French domain term | API/database column |
| --- | --- |
| `numérosuivi` | `tracking_number` |
| `poids` | `weight` |
| `idlivreur` | `courier_id` |
| `idclientexpediteur` | `client_id` |
| `iddestinataire` | `recipient_id` |
| `idzone` | `zone_id` |
| `cheminpreuvelivraison` | `delivery_proof_path` |
| `datecreation` | `created_at` |

### Parcel rules

- A delivery-history entry is created when a parcel is created and whenever its status changes.
- A parcel cannot transition to `DELIVERED` without `delivery_proof_path`.
- An assigned courier must belong to the parcel's zone.

## Local setup

Requirements: Python 3.11+ and PostgreSQL. From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload
```

In Bash, activate the virtual environment with `source .venv/bin/activate` and
copy the environment file with `cp .env.example .env`. The example database URL
uses `localhost`, as required when running the API on the host. Open
<http://localhost:8000/docs> for Swagger UI.

## Seed sample data

With the database running and migrations applied:

```shell
python -m scripts.seed
```

The seed is safe to rerun; it checks existing zones, email addresses, couriers,
and tracking numbers before inserting records.

## API endpoints

Protected endpoints require an `Authorization: Bearer <access_token>` header.
See [Authentication](#authentication) for account setup.

| Method | Path | Role | Description |
| --- | --- | --- | --- |
| `POST` | `/zones/` | `GESTIONNAIRE` | Create a zone |
| `GET` | `/zones/` | `GESTIONNAIRE` | List zones with pagination/sorting |
| `GET`, `PUT`, `DELETE` | `/zones/{zone_id}` | `GESTIONNAIRE` | Read, update, or delete a zone |
| `POST`, `GET` | `/couriers` | Manager | Create or list couriers |
| `GET` | `/couriers/{courier_id}` | Manager or matching courier | Read a courier |
| `PUT`, `DELETE` | `/couriers/{courier_id}` | Manager | Update or delete a courier |
| `POST`, `GET` | `/clients` | Manager | Create or list clients |
| `GET` | `/clients/{client_id}` | Manager or matching client | Read a client |
| `PUT`, `DELETE` | `/clients/{client_id}` | Manager | Update or delete a client |
| `POST`, `GET` | `/recipients` | Manager | Create or list recipients |
| `GET` | `/recipients/{recipient_id}` | Manager | Read a recipient |
| `PUT`, `DELETE` | `/recipients/{recipient_id}` | Manager | Update or delete a recipient |
| `POST` | `/parcels` | Client | Create a parcel |
| `GET` | `/parcels` | Manager | Filter and search parcels |
| `GET` | `/parcels/my` | Courier | List parcels assigned to the courier |
| `GET` | `/parcels/track/{tracking_number}` | Public | Track a parcel |
| `GET` | `/public/colis/{parcel_id}/statut` | Public | Read minimal status, last update, and city |
| `GET` | `/parcels/{parcel_id}` | Manager, owning client, or assigned courier | Read a parcel |
| `PUT`, `DELETE` | `/parcels/{parcel_id}` | Manager | Update or delete a parcel |
| `PATCH` | `/parcels/{parcel_id}/assign` | Manager | Assign a courier |
| `PATCH` | `/parcels/{parcel_id}/status` | Manager or assigned courier | Change parcel status |
| `GET` | `/parcels/{parcel_id}/history` | Manager, owning client, or assigned courier | Read chronological history |
| `POST` | `/auth/register` | Public | Register a client account; returns `UserMe` (201) |
| `POST` | `/auth/login` | Public | Exchange email/password for a bearer token |
| `GET` | `/auth/me` | Authenticated user | Read the current account |
| `POST` | `/chatbot/chat` | Public | Ask a delivery-related question |

## Authentication

Registration creates a client account and its linked client profile. Login
returns a signed JWT; use it as `Authorization: Bearer <access_token>`.
Tokens use the configured `JWT_ALGORITHM` and expire after
`ACCESS_TOKEN_EXPIRE_MINUTES`. The default role assignments are
`GESTIONNAIRE`, `LIVREUR`, and `CLIENT_EXPEDITEUR`. Recipients do not have
accounts; public parcel tracking is available without authentication.

The included seed script creates development accounts:

| Role | Email | Password |
| --- | --- | --- |
| `GESTIONNAIRE` | `manager@smartlogi.example` | `SmartLogiManager123!` |
| `LIVREUR` | `rachid.mansour@smartlogi.example` | `SmartLogiCourier123!` |
| `CLIENT_EXPEDITEUR` | `amal.benali@smartlogi.example` | `SmartLogiClient123!` |

These are demo credentials only; change them before using a non-development
environment. `delivery_proof_path` is a plain string field: there is no
file-upload endpoint.

## Chatbot configuration

The chatbot uses OpenRouter as its primary OpenAI-compatible provider and
Gemini's OpenAI-compatible endpoint as fallback. It retries the fallback once
after a timeout, HTTP 5xx/429 response, or empty primary response. Configure
`LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` for the primary provider, plus
`LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY`, and `LLM_FALLBACK_MODEL` for
the fallback in `.env`.

## Docker

Copy `.env.example` to `.env`, then run:

```shell
docker compose up --build
```

Compose starts PostgreSQL, waits for its health check, applies Alembic
migrations, then starts the API. Its `/health` endpoint checks the database.
The Compose configuration overrides the host database URL with the service
hostname `db`. Visit <http://localhost:8000/docs>.

## Tests

Run the test suite with:

```shell
pytest
```
