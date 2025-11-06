# src/sqlite3_mcp/server.py
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

# MCP Python SDK (fast path)
from mcp.server.fastmcp import FastMCP

APP_NAME = "sqlite3-mcp"

# Resolve DB path:
# 1) SQLITE_PATH env var (absolute or relative)
# 2) movies.sqlite next to pyproject.toml (project root)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = PROJECT_ROOT / "movies.sqlite"
DB_PATH = Path(os.environ.get("SQLITE_PATH", str(DEFAULT_DB))).resolve()

app = FastMCP(APP_NAME)


def _connect(readonly: bool = True) -> sqlite3.Connection:
    """
    Open a SQLite connection. Use URI for read-only when requested.
    """
    if readonly:
        # Read-only connection via URI
        uri = f"file:{DB_PATH.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    else:
        conn = sqlite3.connect(DB_PATH.as_posix(), check_same_thread=False)

    conn.row_factory = sqlite3.Row
    return conn


def _ensure_db_exists() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite file not found at: {DB_PATH}\n"
            "Set SQLITE_PATH=/absolute/path/to/your.sqlite or place movies.sqlite at project root."
        )


@app.tool()
def ping() -> str:
    """
    Quick health check. Returns 'pong' if the server is responsive.
    """
    _ensure_db_exists()
    return "pong"


@app.tool()
def db_path() -> str:
    """
    Return the absolute path of the SQLite database file in use.
    """
    _ensure_db_exists()
    return str(DB_PATH)


@app.tool()
def list_tables() -> List[str]:
    """
    List all user tables in the SQLite database.
    """
    _ensure_db_exists()
    with _connect(readonly=True) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
        ).fetchall()
    return [r["name"] for r in rows]


@app.tool()
def describe_table(table: str) -> List[Dict[str, Any]]:
    """
    Describe a table's columns (name, type, notnull, default, pk).
    """
    _ensure_db_exists()
    with _connect(readonly=True) as conn:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return [
        {
            "cid": r["cid"],
            "name": r["name"],
            "type": r["type"],
            "notnull": bool(r["notnull"]),
            "default_value": r["dflt_value"],
            "primary_key": bool(r["pk"]),
        }
        for r in rows
    ]


@app.tool()
def preview(table: str, limit: int = 25, offset: int = 0) -> List[Dict[str, Any]]:
    """
    Preview rows from a table.
    """
    _ensure_db_exists()
    if limit < 0 or offset < 0:
        raise ValueError("limit and offset must be non-negative")
    with _connect(readonly=True) as conn:
        rows = conn.execute(
            f"SELECT * FROM {table} LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()
    return [dict(r) for r in rows]


@app.tool()
def run_select(sql: str, params: Optional[Dict[str, Any]] = None, limit: int = 1000) -> List[Dict[str, Any]]:
    """
    Run a read-only SELECT. Rejects any non-SELECT statements for safety.
    Use named parameters in your SQL like: SELECT * FROM movies WHERE year = :y
    and pass params={"y": 1994}.
    """
    _ensure_db_exists()
    text = sql.strip().lstrip("(").upper()
    if not text.startswith("SELECT"):
        raise ValueError("Only SELECT statements are allowed in run_select.")
    if limit <= 0:
        raise ValueError("limit must be positive")

    with _connect(readonly=True) as conn:
        cursor = conn.execute(sql, params or {})
        rows = cursor.fetchmany(limit)
    return [dict(r) for r in rows]


@app.tool()
def run_exec(sql: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Execute a write statement (INSERT/UPDATE/DELETE/DDL).
    Returns rows_affected and last_row_id.
    """
    _ensure_db_exists()
    text = sql.strip()
    if not text:
        raise ValueError("SQL is empty.")

    with _connect(readonly=False) as conn:
        cur = conn.execute(sql, params or {})
        conn.commit()
        return {
            "rows_affected": cur.rowcount,
            "last_row_id": cur.lastrowid,
        }


@app.tool()
def explain(sql: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Run EXPLAIN QUERY PLAN for a SELECT to see how SQLite will execute it.
    """
    _ensure_db_exists()
    text = sql.strip().lstrip("(").upper()
    if not text.startswith("SELECT"):
        raise ValueError("Only SELECT statements can be explained.")
    with _connect(readonly=True) as conn:
        rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params or {}).fetchall()
    return [dict(r) for r in rows]


if __name__ == "__main__":
    # Start the MCP server over stdio.
    # Clients (like ChatGPT with MCP) will launch this as a subprocess.
    # Optionally set SQLITE_PATH before running to point at your DB file.
    app.run()