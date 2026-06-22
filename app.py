from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, g, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "database.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = "portfolio-project-secret-key"


def get_db() -> sqlite3.Connection:
    """Возвращает соединение с SQLite для текущего запроса."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_: BaseException | None) -> None:
    """Закрывает соединение с БД после завершения запроса."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Создаёт таблицу задач, если её ещё нет."""
    db = sqlite3.connect(DATABASE)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Новая'
        )
        """
    )
    db.commit()
    db.close()


@app.route("/")
def index() -> str:
    """Главная страница со списком задач."""
    db = get_db()
    tasks = db.execute(
        "SELECT id, title, description, status FROM tasks ORDER BY id DESC"
    ).fetchall()
    return render_template("index.html", tasks=tasks)


@app.route("/add", methods=["GET", "POST"])
def add_task() -> str:
    """Добавление новой задачи."""
    error = ""

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not title:
            error = "Введите название задачи."
        else:
            db = get_db()
            db.execute(
                "INSERT INTO tasks (title, description) VALUES (?, ?)",
                (title, description),
            )
            db.commit()
            return redirect(url_for("index"))

    return render_template("add.html", error=error)


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle_status(task_id: int) -> Any:
    """Переключает статус задачи между 'Новая' и 'Готово'."""
    db = get_db()
    task = db.execute("SELECT status FROM tasks WHERE id = ?", (task_id,)).fetchone()

    if task is not None:
        new_status = "Готово" if task["status"] != "Готово" else "Новая"
        db.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
        db.commit()

    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id: int) -> Any:
    """Удаляет задачу по id."""
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
