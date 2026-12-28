import os
from typing import Annotated
from uuid import uuid4
from datetime import date
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, StringConstraints
from dotenv import load_dotenv

load_dotenv()

COLS = '''id, title, status, created_date AS "createdAt",
    due_date AS "dueDate", project_id AS "projectId"'''

PCOLS = '''id, name, description, created_date AS "createdAt",
    due_date AS "dueDate", task_status AS "statuses"'''

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class NewTask(BaseModel):
    title: Title

class TaskChanges(BaseModel):
    title: Title | None = None
    projectId: str | None = None
    done: bool | None = None
    dueDate: date | None = None
    
class ProjectData(BaseModel):
    name: Title
    description: str | None = None
    dueDate: date | None = None
    statuses: list[Title] = Field(["To do", "In progress", "Done"], min_length=2)

def save_project(sql: str, params: tuple):
    try:
        return one(query(sql, params))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "A project with that name already exists")    

def query(sql: str, params: tuple = ()) -> list[dict]:
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else []

def one(rows: list[dict]) -> dict:
    if not rows:
        raise HTTPException(404, "Task not found")
    return rows[0]

@app.get("/tasks")
def list_tasks():
    return query(f"SELECT {COLS} FROM tasks ORDER BY created_date")

@app.post("/tasks", status_code=201)
def add_task(body: NewTask):
    return one(query(
        f"INSERT INTO tasks (id, title) VALUES (%s, %s) RETURNING {COLS}",
        (str(uuid4()), body.title),
    ))

@app.patch("/tasks/{task_id}")
def update_task(task_id: str, body: TaskChanges):
    sent = body.model_fields_set
    return one(query(
        "UPDATE tasks SET title = COALESCE(%s, title), done = COALESCE(%s, done), "
        "project_id = CASE WHEN %s THEN %s ELSE project_id END, "
        "due_date = CASE WHEN %s THEN %s::date ELSE due_date END "
        f"WHERE id = %s RETURNING {COLS}",
        (body.title, body.done,
         "projectId" in sent, body.projectId,
         "dueDate" in sent, body.dueDate,
         task_id),
    ))

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: str):
    one(query("DELETE FROM tasks WHERE id = %s RETURNING id", (task_id,)))

@app.get("/projects")
def list_projects():
    return query(f"SELECT {PCOLS} FROM projects ORDER BY name")

@app.post("/projects", status_code=201)
def add_project(body: ProjectData):
    return save_project(
        "INSERT INTO projects (id, name, description, due_date, task_status) "
        f"VALUES (%s, %s, %s, %s, %s) RETURNING {PCOLS}",
        (str(uuid4()), body.name, body.description, body.dueDate, body.statuses),
    )

@app.put("/projects/{project_id}")
def update_project(project_id: str, body: ProjectData):
    project = save_project(
        "UPDATE projects SET name = %s, description = %s, due_date = %s, "
        f"task_status = %s WHERE id = %s RETURNING {PCOLS}",
        (body.name, body.description, body.dueDate, body.statuses, project_id),
    )
    # keep tasks in range if the list got shorter
    query("UPDATE tasks SET status = LEAST(status, %s) WHERE project_id = %s",
          (len(body.statuses) - 1, project_id))
    return project

@app.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str):
    # keeps the tasks, just unlinks them
    one(query(
        "WITH unlinked AS (UPDATE tasks SET project_id = NULL WHERE project_id = %s) "
        "DELETE FROM projects WHERE id = %s RETURNING id",
        (project_id, project_id),
    ))