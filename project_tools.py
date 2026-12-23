"""Curio 的三个工具：创建项目、添加任务、查询任务。

约定：返回 dict；出错返回 {"error": "..."}，由模型决定怎么跟用户解释。
"""

from memory import get_conn, init_db
from registry import tool

init_db()  # 导入时保证表已存在

VALID_PRIORITY = {"low", "medium", "high"}


@tool(
    name="create_project",
    description="创建一个新项目。用户说要做什么事、要产出某个成果时使用。返回新的 project_id，后续添加任务需要用它。",
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "项目名称，简短具体"},
            "description": {"type": "string", "description": "项目目标说明，可留空"},
            "deadline": {"type": "string", "description": "截止日期，格式 YYYY-MM-DD；不确定就传空字符串"},
        },
        "required": ["name"],
    },
)
def create_project(name, description="", deadline=""):
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO projects (name, description, deadline) VALUES (?, ?, ?)",
            (name.strip(), (description or "").strip(), (deadline or "").strip()),
        )
        conn.commit()
        return {"project_id": cur.lastrowid, "name": name.strip(), "message": "项目已创建"}
    finally:
        conn.close()


@tool(
    name="add_task",
    description="给一个已存在的项目添加任务。必须知道 project_id，它来自 create_project 的返回结果。",
    parameters={
        "type": "object",
        "properties": {
            "project_id": {"type": "integer", "description": "所属项目 id"},
            "title": {"type": "string", "description": "任务名称，动词开头，具体可执行"},
            "description": {"type": "string", "description": "任务说明，可留空"},
            "priority": {"type": "string", "description": "优先级：low / medium / high"},
        },
        "required": ["project_id", "title"],
    },
)
def add_task(project_id, title, description="", priority="medium"):
    conn = get_conn()
    try:
        exists = conn.execute(
            "SELECT id FROM projects WHERE id = ?", (int(project_id),)
        ).fetchone()
        if exists is None:
            return {"error": f"项目 {project_id} 不存在，请先创建项目"}

        if priority not in VALID_PRIORITY:
            priority = "medium"

        cur = conn.execute(
            "INSERT INTO tasks (project_id, title, description, priority) VALUES (?, ?, ?, ?)",
            (int(project_id), title.strip(), (description or "").strip(), priority),
        )
        conn.commit()
        return {
            "task_id": cur.lastrowid,
            "project_id": int(project_id),
            "title": title.strip(),
            "priority": priority,
            "message": "任务已添加",
        }
    finally:
        conn.close()


@tool(
    name="list_tasks",
    description="查询某个项目下的全部任务及其状态。用户问某个项目有哪些任务、任务数量或状态时使用。",
    parameters={
        "type": "object",
        "properties": {
            "project_id": {"type": "integer", "description": "项目 id"},
        },
        "required": ["project_id"],
    },
)
def list_tasks(project_id):
    conn = get_conn()
    try:
        project = conn.execute(
            "SELECT id, name FROM projects WHERE id = ?", (int(project_id),)
        ).fetchone()
        if project is None:
            return {"error": f"项目 {project_id} 不存在"}

        rows = conn.execute(
            "SELECT id, title, description, status, priority FROM tasks "
            "WHERE project_id = ? ORDER BY id",
            (int(project_id),),
        ).fetchall()

        return {
            "project_id": int(project_id),
            "project_name": project["name"],
            "count": len(rows),
            "tasks": [dict(r) for r in rows],
        }
    finally:
        conn.close()
