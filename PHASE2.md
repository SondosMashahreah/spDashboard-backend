# SolarGuard accounts

Use the project's Python virtual environment and existing PostgreSQL settings in .env.
For a new checkout copy .env.example to .env and set the database credentials.
Keep FRONTEND_URL=http://localhost:9002 for local development.

```powershell
python -m pip install -r requirements.txt
docker compose up -d postgres mailpit
# Wait for PostgreSQL to be healthy
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 9000
```

Run npm run dev in the patched frontend and visit http://localhost:9002.
Mailpit captures all local registration messages at http://127.0.0.1:11026.
Anyone with local inbox access can see the codes. This setup only simulates mailbox ownership.
For external delivery use an authenticated STARTTLS SMTP server and configure SMTP_HOST,
SMTP_PORT, SMTP_FROM, SMTP_USER and SMTP_PASSWORD outside version control.
Use HTTPS with a same-site frontend and API and set FRONTEND_URL to the exact browser origin.

Under /api/v1/auth, POST register with email, then POST verify with email, code
and password (15 characters minimum). The newest six-digit code expires in ten minutes.
POST login with email and password. GET me restores the current session.
POST logout revokes it. Send credentials and include X-SolarGuard with value 1
on writes from the configured origin. Sessions last 12 hours.
New accounts start without devices. Demo data remains separate.

## Integration tests

Point the database environment variables at a disposable PostgreSQL database.
Run these from the backend directory.

```powershell
python -m pip install -r requirements-test.txt
python -m alembic upgrade head
python -m unittest tests.test_accounts
```
