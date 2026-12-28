CREATE TABLE IF NOT EXISTS projects (
    id text PRIMARY KEY,
    name text NOT NULL CONSTRAINT unique_project_name UNIQUE,
    description text,
    created_date date DEFAULT CURRENT_DATE,
    due_date date
);

CREATE TABLE IF NOT EXISTS tasks (
    id text PRIMARY KEY,
    title text NOT NULL,
    done boolean NOT NULL DEFAULT false,
    created_date timestamptz NOT NULL DEFAULT now(),
    due_date date,
    project_id text REFERENCES projects (id)
);