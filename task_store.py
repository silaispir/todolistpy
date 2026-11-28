import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path


CATEGORIES = ("Kişisel", "Okul", "Proje", "Diğer")
PRIORITIES = {"normal": "Normal", "high": "Yüksek", "low": "Düşük"}
PRIORITY_RANK = {"high": 0, "normal": 1, "low": 2}


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    category: str
    priority: str
    due_date: date | None
    completed: bool


class TaskStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'normal',
                    due_date TEXT,
                    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1))
                )
            """)

    def list_tasks(self) -> list[Task]:
        rows = self.connection.execute(
            "SELECT id, title, category, priority, due_date, completed FROM tasks ORDER BY id DESC"
        )
        return [
            Task(
                row["id"], row["title"], row["category"], row["priority"],
                date.fromisoformat(row["due_date"]) if row["due_date"] else None,
                bool(row["completed"]),
            )
            for row in rows
        ]

    def save(self, title: str, category: str, priority: str, due_date: date | None, task_id=None) -> int:
        title = title.strip()
        if not 1 <= len(title) <= 120 or category not in CATEGORIES or priority not in PRIORITIES:
            raise ValueError("Görev adını, kategorisini ve önceliğini kontrol et.")
        values = (title, category, priority, due_date.isoformat() if due_date else None)
        with self.connection:
            if task_id is None:
                cursor = self.connection.execute(
                    "INSERT INTO tasks (title, category, priority, due_date) VALUES (?, ?, ?, ?)", values
                )
                return cursor.lastrowid
            self.connection.execute(
                "UPDATE tasks SET title = ?, category = ?, priority = ?, due_date = ? WHERE id = ?",
                (*values, task_id),
            )
        return task_id

    def set_completed(self, task_id: int, completed: bool):
        with self.connection:
            self.connection.execute("UPDATE tasks SET completed = ? WHERE id = ?", (completed, task_id))

    def delete(self, task_id: int):
        with self.connection:
            self.connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    def close(self):
        self.connection.close()
