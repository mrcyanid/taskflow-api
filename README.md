# TaskFlow API

A backend-focused task management API built with FastAPI. Built specifically to
demonstrate the things a Backend/SDE interview actually probes for beyond basic
CRUD: authenticated ownership, pagination, filtering, indexing decisions, rate
limiting, background work, and automated tests.

## Architecture

```
Client
  │
  ▼
FastAPI app (app/main.py)
  ├── /auth  → register (bcrypt hash) + login (issues JWT)
  ├── /tasks → JWT-protected CRUD, scoped to the logged-in user
  │             ├── rate-limited (slowapi, 10 requests/min on create)
  │             ├── paginated + filterable by status
  │             └── fires a background notification after create
  └── SQLAlchemy ORM → SQLite (dev) / PostgreSQL (prod, one env var swap)
```

**Why these specific choices** (worth saying out loud in an interview):
- JWT auth with `sub` = user id, decoded on every request via a FastAPI dependency
  (`app/deps.py`) — keeps auth logic out of the route handlers.
- Every task is scoped to `owner_id`; there's a composite index on
  `(owner_id, status)` because "give me my tasks with status X" is the query
  this API will run the most.
- Notifications run via `BackgroundTasks` so the API responds immediately
  instead of blocking on a slow mail/SMS call. Swap for Celery + Redis if you
  need retries or a separate worker process — the comment in
  `app/routers/tasks.py` shows exactly where.
- Rate limiting is per-route, not global, since login/register should have
  different limits than task creation in a real system.

## Project structure

```
taskflow-api/
├── app/
│   ├── main.py          # app instance, router wiring, table creation
│   ├── database.py      # engine/session setup
│   ├── models.py        # SQLAlchemy models (User, Task)
│   ├── schemas.py        # Pydantic request/response models
│   ├── auth_utils.py     # password hashing + JWT encode/decode
│   ├── deps.py            # get_current_user dependency
│   └── routers/
│       ├── auth.py       # /auth/register, /auth/login
│       └── tasks.py      # /tasks CRUD + pagination + rate limit
├── tests/
│   ├── conftest.py       # test DB + reusable fixtures
│   ├── test_auth.py
│   └── test_tasks.py
├── requirements.txt
├── .env.example
└── .gitignore
```

## Setup (local)

1. **Clone/unzip and enter the folder, then create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create your environment file:**
   ```bash
   cp .env.example .env
   ```
   Then open `.env` and replace `SECRET_KEY` with a real random value:
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   Paste that output as `SECRET_KEY=...` in `.env`.

4. **Run the server:**
   ```bash
   uvicorn app.main:app --reload
   ```

5. **Open the interactive docs:** http://127.0.0.1:8000/docs
   - Use `POST /auth/register` to create a user
   - Use `POST /auth/login` (click the padlock icon, log in there) to get a token
   - Then try `POST /tasks/`, `GET /tasks/`, etc. — the docs page handles the
     Bearer token for you once you've logged in through the padlock.

## Running the tests

```bash
pytest -v
```

18 tests covering registration, login, auth failures, per-user task isolation,
pagination, status filtering, update, delete, and 404 handling.

## Switching from SQLite to PostgreSQL

Change one line in `.env`:
```
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<dbname>
```
Add `psycopg2-binary` to `requirements.txt` and reinstall. No code changes
needed — that's the point of going through SQLAlchemy instead of raw queries.

## Deploying (Render, free tier)

1. Push this project to a GitHub repo.
2. On [render.com](https://render.com), create a new **Web Service** from that repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add your `.env` variables under Render's **Environment** tab (never commit
   `.env` itself — it's already in `.gitignore`).
6. Optional: add a free Render PostgreSQL instance and point `DATABASE_URL` at it.

Once deployed, your live Swagger docs will be at `https://<your-app>.onrender.com/docs`
— put that link directly on your resume next to this project.

## What to say on your resume

- "Designed a JWT-authenticated task management REST API with per-user data
  isolation, composite database indexing, and rate-limited endpoints"
- "Implemented pagination and status-based filtering for scalable list
  endpoints; wrote 18 automated tests covering auth and CRUD flows"
- "Used FastAPI BackgroundTasks for asynchronous notification handling
  without blocking the request/response cycle"
