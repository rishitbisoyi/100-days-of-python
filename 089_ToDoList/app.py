from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "tasks.db"

app = Flask(__name__)
app.config["DB_PATH"] = os.environ.get("KANBAN_DB_PATH", str(DEFAULT_DB_PATH))

VALID_STATUSES = ("todo", "in_progress", "done")
VALID_PRIORITIES = ("low", "medium", "high")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(app.config["DB_PATH"])
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the tasks table and seed starter tasks if empty."""
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'todo',
                priority TEXT NOT NULL DEFAULT 'medium',
                due_date TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO tasks (title, description, status, priority, due_date) VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        "Design Kanban board layout",
                        "Create responsive To Do, In Progress, and Done columns.",
                        "done",
                        "high",
                        "",
                    ),
                    (
                        "Implement drag-and-drop",
                        "Persist column changes via PATCH /api/tasks/<id>.",
                        "in_progress",
                        "high",
                        "",
                    ),
                    (
                        "Add your first custom task",
                        "Click '+ New Task' above to get started.",
                        "todo",
                        "low",
                        "",
                    ),
                ],
            )
        conn.commit()


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "priority": row["priority"],
        "due_date": row["due_date"],
    }


@app.route("/")
def index():
    init_db()
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    tasks = [row_to_dict(r) for r in rows]
    return render_template("index.html", tasks=tasks)


@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    init_db()
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return jsonify({"tasks": [row_to_dict(r) for r in rows]})


@app.route("/api/tasks", methods=["POST"])
def create_task():
    init_db()
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return jsonify({"error": "Title is required"}), 400

    description = str(data.get("description", "")).strip()
    status = data.get("status", "todo")
    if status not in VALID_STATUSES:
        status = "todo"
    priority = data.get("priority", "medium")
    if priority not in VALID_PRIORITIES:
        priority = "medium"
    due_date = str(data.get("due_date", "")).strip()

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, description, status, priority, due_date) VALUES (?, ?, ?, ?, ?)",
            (title, description, status, priority, due_date),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify({"task": row_to_dict(row)}), 201


@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id: int):
    init_db()
    data = request.get_json(silent=True) or {}
    updates: list[str] = []
    params: list[Any] = []

    if "status" in data and data["status"] in VALID_STATUSES:
        updates.append("status = ?")
        params.append(data["status"])
    if "priority" in data and data["priority"] in VALID_PRIORITIES:
        updates.append("priority = ?")
        params.append(data["priority"])
    if "title" in data and str(data["title"]).strip():
        updates.append("title = ?")
        params.append(str(data["title"]).strip())
    if "description" in data:
        updates.append("description = ?")
        params.append(str(data["description"]).strip())
    if "due_date" in data:
        updates.append("due_date = ?")
        params.append(str(data["due_date"]).strip())

    if not updates:
        return jsonify({"error": "No valid fields to update"}), 400

    params.append(task_id)
    with get_db() as conn:
        cur = conn.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Task not found"}), 404
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return jsonify({"task": row_to_dict(row)})


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id: int):
    init_db()
    with get_db() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"deleted": task_id})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5001)
