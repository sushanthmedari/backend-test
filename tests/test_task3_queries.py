"""Task 3 — implement small SQL helpers in catalog/queries.py.

Independent of Task 1: these tests open SQLite with a plain file path and do
not use catalog.db.connect().

`kind` is a column on table `items` (text per row), not a table or SQL type.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from catalog.queries import clear_note, count_by_kind, list_item_ids_for_kind

_SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  kind TEXT NOT NULL,
  tag TEXT,
  note TEXT
);
"""


@pytest.fixture()
def task3_db(tmp_path: Path):
    """Working DB for Task 3 only — bypasses the buggy Task 1 connect()."""
    path = tmp_path / "task3.db"
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    conn.commit()
    yield conn, path
    conn.close()


def _seed(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DELETE FROM items;
        INSERT INTO items (item_id, title, kind, tag, note) VALUES
          ('a', 'A', 'text', NULL, 'keep'),
          ('b', 'B', 'system', 'heartbeat', 'drop-me'),
          ('c', 'C', 'system', 'manual', 'also'),
          ('d', 'D', 'text', NULL, NULL);
        """
    )
    conn.commit()


def test_count_by_kind(task3_db):
    conn, _path = task3_db
    _seed(conn)
    assert count_by_kind(conn) == {"system": 2, "text": 2}


def test_list_item_ids_for_kind(task3_db):
    conn, _path = task3_db
    _seed(conn)
    assert list_item_ids_for_kind(conn, "system") == ["b", "c"]
    assert list_item_ids_for_kind(conn, "text") == ["a", "d"]
    assert list_item_ids_for_kind(conn, "missing") == []


def test_clear_note_persists(task3_db):
    conn, path = task3_db
    _seed(conn)
    clear_note(conn, "b")
    conn.close()

    conn2 = sqlite3.connect(path)
    conn2.row_factory = sqlite3.Row
    try:
        row = conn2.execute(
            "SELECT note FROM items WHERE item_id = 'b'"
        ).fetchone()
        assert row is not None
        assert row["note"] is None

        other = conn2.execute(
            "SELECT note FROM items WHERE item_id = 'a'"
        ).fetchone()
        assert other["note"] == "keep"
    finally:
        conn2.close()
