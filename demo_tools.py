"""临时假工具，只用于验证 Agent Loop 能连续调工具。
阶段 2-2 会把它换成 SQLite 真实现。
"""

from registry import tool

FAKE_TASKS = {
    1: [
        {"id": 1, "title": "收集数学与宇宙相关资料", "status": "todo"},
        {"id": 2, "title": "写 60 秒脚本", "status": "todo"},
    ],
    2: [
        {"id": 3, "title": "制作分镜", "status": "done"},
    ],
}


@tool(
    name="list_tasks",
    description="查询某个项目下的所有任务。用户询问某项目有哪些任务、任务数量或状态时使用。",
    parameters={
        "type": "object",
        "properties": {
            "project_id": {
                "type": "integer",
                "description": "项目编号，例如 1 或 2",
            }
        },
        "required": ["project_id"],
    },
)
def list_tasks(project_id):
    tasks = FAKE_TASKS.get(int(project_id))
    if tasks is None:
        return {"error": f"没有找到项目 {project_id}"}
    return {"project_id": project_id, "count": len(tasks), "tasks": tasks}