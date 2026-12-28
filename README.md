# Task Tracker (API)

REST API for the Task Tracker, built with FastAPI and PostgreSQL.

## Setup (Windows PowerShell)

1. Create a PostgreSQL database, then run `schema.sql` on it (for example in the pgAdmin Query Tool).
2. Install the packages:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Create a `.env` file beside `main.py`:

```
DATABASE_URL="host=localhost dbname=YOUR_DB_NAME user=postgres password=YOUR_PASSWORD"
```

4. Start the server:

```powershell
fastapi dev main.py
```

API docs: http://127.0.0.1:8000/docs

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET, POST | `/tasks` | List or add tasks |
| PATCH, DELETE | `/tasks/{task_id}` | Update or delete a task |
| GET, POST | `/projects` | List or add projects |
| PUT, DELETE | `/projects/{project_id}` | Update or delete a project (its tasks are kept) |

There is no login yet, so do not expose this publicly.