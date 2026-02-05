from __future__ import annotations
import sqlite3
from typing import List, Dict
from pathlib import Path

def init_db(conn: sqlite3.Connection) -> None:
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema)
    conn.commit()

def _insert_many(conn: sqlite3.Connection, table: str, rows: List[dict]) -> None:
    if not rows:
        return
    cols = list(rows[0].keys())
    sql = f"INSERT OR REPLACE INTO {table} ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})"
    conn.executemany(sql, [[r.get(c) for c in cols] for r in rows])
    conn.commit()

def store(conn: sqlite3.Connection, payload: Dict[str, List[dict]]) -> None:
    _insert_many(conn, "lab_report", payload.get("report", []))
    _insert_many(conn, "lab_sample", payload.get("samples", []))
    _insert_many(conn, "lab_result", payload.get("results", []))
    _insert_many(conn, "lab_equipment", payload.get("equipment", []))
    _insert_many(conn, "lab_procedure", payload.get("procedures", []))
    _insert_many(conn, "lab_note", payload.get("notes", []))
