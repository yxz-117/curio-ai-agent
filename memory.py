"""memory：所有需要留下来的东西。

1) SQLite：projects / tasks / messages
2) 对话上下文：按 session_id 存取 messages，刷新和重启都不丢
"""

import json
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(os.environ.get("CURIO_DB_PATH", Path(__file__).parent / "curio.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT DEFAULT '',
    deadline    TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  INTEGER NOT NULL,
    title       TEXT NOT NULL,
    description TEXT DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'todo',
    priority    TEXT NOT NULL DEFAULT 'medium',
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id   TEXT NOT NULL DEFAULT 'default',
    role         TEXT NOT NULL,
    content      TEXT DEFAULT '',
    tool_calls   TEXT,
    tool_call_id TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
    return DB_PATH


def new_messages(system_prompt, user_message):
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]


def load_messages(session_id="default"):
    """按顺序读回这个会话的全部消息，转成 OpenAI 消息格式。"""
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT role, content, tool_calls, tool_call_id FROM messages "
            "WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
    finally:
        conn.close()

    out = []
    for r in rows:
        m = {"role": r["role"], "content": r["content"] or ""}
        if r["tool_calls"]:
            m["tool_calls"] = json.loads(r["tool_calls"])
        if r["tool_call_id"]:
            m["tool_call_id"] = r["tool_call_id"]
        out.append(m)
    return out


def save_message(session_id, message):
    """写一条消息进去。tool_calls 是嵌套结构，存成 JSON 字符串。"""
    tool_calls = message.get("tool_calls")
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_calls, tool_call_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                session_id,
                message.get("role"),
                message.get("content") or "",
                json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None,
                message.get("tool_call_id"),
            ),
        )
        conn.commit()
    finally:
        conn.close()
