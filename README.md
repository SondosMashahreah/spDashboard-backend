# spDashboard Backend

Backend service for the spDashboard project.

## Technology Stack

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- Docker
- DBeaver

## Local Development

1. Create and activate a Python virtual environment.
2. Install dependencies from `requirements.txt`.
3. Copy `.env.example` to `.env` and configure credentials.
4. Start PostgreSQL using `docker compose up -d`.
5. Apply database migrations using `alembic upgrade head`.
6. Start the API using `uvicorn app.main:app --reload --port 9000`.

## Ports

- Backend API: 9000
- PostgreSQL: 10000
- Frontend: 9002

## API Documentation

http://127.0.0.1:9000/docs

## Frontend Repository

https://github.com/SondosMashahreah/spDashboard-frontend