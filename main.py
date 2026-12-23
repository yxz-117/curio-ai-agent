"""Curio 后端：FastAPI 提供 API + 返回前端页面。"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

import project_tools  # noqa: F401  导入即注册三个工具
from core import run_agent
from memory import get_conn

BASE_DIR = Path(__file__).parent
VALID_STATUS = {"todo", "doing", "done"}

app = FastAPI(
    title="Curio API",
    version="0.1.0",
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


class TaskPatch(BaseModel):
    status: str


# ---------------- 页面 ----------------

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "index.html")


# ---------------- Agent ----------------

def build_trace(messages):
    """把 Agent 的 messages 提炼成执行过程：调了哪个工具、什么参数、返回了什么。"""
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


@app.post("/api/chat", summary="与 Agent 对话")
def chat(inp: ChatIn):
    answer, messages = run_agent(inp.message, max_steps=10, verbose=False)
    return {
        "answer": answer,
        "message_count": len(messages),
        "trace": build_trace(messages),
    }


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
