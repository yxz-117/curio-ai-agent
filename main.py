"""Curio 后端：FastAPI 提供 API + 返回前端页面。"""

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

import project_tools  # noqa: F401  导入即注册三个工具
from core import run_agent
from memory import get_conn, load_messages, save_message
from prompt import SYSTEM_PROMPT

BASE_DIR = Path(__file__).parent
VALID_STATUS = {"todo", "doing", "done"}
PID_RE = re.compile(r'"project_id"\s*:\s*(\d+)')

app = FastAPI(
    title="Curio API",
    version="0.3.0",
    description="Turn Your Ideas Into Reality.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatIn(BaseModel):
    message: str
    session_id: str = "default"


class TaskPatch(BaseModel):
    status: str


# ---------------- 页面 ----------------

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "index.html")


# ---------------- Agent ----------------

def build_trace(messages):
    """提炼执行过程：调了哪个工具、什么参数、返回了什么。"""
    trace, pending = [], {}
    for m in messages:
        if m.get("role") == "assistant":
            for tc in (m.get("tool_calls") or []):
                item = {
                    "tool": tc["function"]["name"],
                    "args": tc["function"]["arguments"],
                    "result": "",
                }
                trace.append(item)
                pending[tc["id"]] = item
        elif m.get("role") == "tool":
            item = pending.get(m.get("tool_call_id"))
            if item is not None:
                item["result"] = (m.get("content") or "")[:300]
    return trace


def touched_projects(trace):
    """从工具的参数和返回值里找出这一轮涉及的项目 id。"""
    ids = set()
    for item in trace or []:
        for text in (item.get("args") or "", item.get("result") or ""):
            for m in PID_RE.findall(text):
                ids.add(int(m))
    return sorted(ids)


def build_history(messages):
    """把存下来的 messages 转成页面能渲染的对话记录，并标出每条关联的项目。"""
    items, pending, last_user = [], [], None

    for m in messages:
        role = m.get("role")
        if role == "system":
            continue

        if role == "user":
            items.append({"type": "user", "text": m.get("content") or "", "projects": []})
            last_user = len(items) - 1

        elif role == "assistant":
            calls = m.get("tool_calls") or []
            for tc in calls:
                pending.append(
                    {
                        "tool": tc["function"]["name"],
                        "args": tc["function"]["arguments"],
                        "result": "",
                    }
                )
            if not calls and (m.get("content") or "").strip():
                ids = touched_projects(pending)
                items.append(
                    {
                        "type": "assistant",
                        "text": m.get("content"),
                        "trace": pending,
                        "projects": ids,
                    }
                )
                if last_user is not None:
                    items[last_user]["projects"] = ids
                pending = []
                last_user = None

        elif role == "tool":
            for item in pending:
                if not item["result"]:
                    item["result"] = (m.get("content") or "")[:300]
                    break

    return items


@app.post("/api/chat", summary="与 Agent 对话")
def chat(inp: ChatIn):
    sid = inp.session_id or "default"

    history = load_messages(sid)
    if not history:
        history = [{"role": "system", "content": SYSTEM_PROMPT}]
        save_message(sid, history[0])

    user_msg = {"role": "user", "content": inp.message}
    history.append(user_msg)
    save_message(sid, user_msg)

    start = len(history)
    answer, messages = run_agent(
        inp.message, messages=history, max_steps=10, verbose=False
    )

    for m in messages[start:]:
        save_message(sid, m)

    return {
        "answer": answer,
        "message_count": len(messages),
        "trace": build_trace(messages),
        "session_id": sid,
    }


@app.get("/api/session/messages", summary="读取对话历史")
def session_messages(session_id: str = "default"):
    return build_history(load_messages(session_id))


@app.get("/api/health", summary="健康检查")
def health():
    return {"ok": True, "service": "curio"}


# ---------------- 项目 ----------------

@app.get("/api/projects", summary="项目列表")
def list_projects():
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT id, name, description, deadline, created_at "
            "FROM projects ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.get("/api/projects/{project_id}", summary="项目详情（含任务）")
def get_project(project_id: int):
    conn = get_conn()
    try:
        project = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="项目不存在")
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE project_id = ? ORDER BY id", (project_id,)
        ).fetchall()
    finally:
        conn.close()

    data = dict(project)
    data["tasks"] = [dict(t) for t in tasks]
    return data


@app.get("/api/projects/{project_id}/tasks", summary="某项目的任务")
def list_project_tasks(project_id: int):
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE project_id = ? ORDER BY id", (project_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/export", summary="导出 Markdown 计划")
def export_project(project_id: int):
    conn = get_conn()
    try:
        project = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="项目不存在")
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE project_id = ? ORDER BY id", (project_id,)
        ).fetchall()
    finally:
        conn.close()

    done = sum(1 for t in tasks if t["status"] == "done")
    high_left = [t for t in tasks if t["priority"] == "high" and t["status"] != "done"]

    lines = [f"# {project['name']}", ""]
    if project["description"]:
        lines += [project["description"], ""]
    lines += [f"截止日期：{project['deadline'] or '未设置'}", ""]

    lines += ["## 任务清单", ""]
    for t in tasks:
        mark = "[x]" if t["status"] == "done" else "[ ]"
        status = {"todo": "待办", "doing": "进行中", "done": "已完成"}.get(
            t["status"], t["status"]
        )
        lines.append(f"- {mark} ({t['priority']}) {t['title']} — {status}")

    lines += ["", "## 执行建议", ""]
    lines.append(f"- 共 {len(tasks)} 个任务，已完成 {done} 个。")
    if high_left:
        lines.append(f"- 先处理高优先级任务：{high_left[0]['title']}")
    else:
        lines.append("- 暂无未完成的高优先级任务，可按顺序推进剩余任务。")

    return PlainTextResponse(
        "\n".join(lines),
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="project-{project_id}.md"'
        },
    )


# ---------------- 任务 ----------------

@app.patch("/api/tasks/{task_id}", summary="修改任务状态")
def update_task(task_id: int, patch: TaskPatch):
    if patch.status not in VALID_STATUS:
        raise HTTPException(status_code=400, detail="status 只能是 todo / doing / done")

    conn = get_conn()
    try:
        cur = conn.execute(
            "UPDATE tasks SET status = ? WHERE id = ?", (patch.status, task_id)
        )
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="任务不存在")
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    finally:
        conn.close()

    return dict(row)
