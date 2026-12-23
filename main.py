"""入口。这一轮还是命令行，第 7 步会改成 FastAPI 提供 /api/* 接口。"""

import sys

import project_tools  # noqa: F401  导入即注册三个工具
from core import run_agent
from registry import list_tool_names


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else (
        "我想在 7 天内做一部关于数学和宇宙的 AI 短片。"
        "先帮我创建项目，再拆成 3 个具体任务加进去，最后把任务列表列给我。"
    )
    print("可用工具：", list_tool_names())
    print("用户：", question)
    print("-" * 60)
    answer, msgs = run_agent(question, max_steps=10)
    print("-" * 60)
    print("Curio：", answer)
    print(f"[调试] 本轮共 {len(msgs)} 条消息")


if __name__ == "__main__":
    main()
