"""命令行入口。

用法：python main.py
（也可以 python main.py "你的需求"，但第一次先用默认问题验证。）
"""

import sys

import demo_tools  # noqa: F401  导入这个模块 = 把里面的工具注册进 registry
from core import run_agent
from registry import list_tool_names


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else (
        "帮我看看项目 1 有多少个任务；如果数量大于 1，"
        "再查一下项目 2 的任务，然后告诉我哪个项目任务更多。"
    )
    print("可用工具：", list_tool_names())
    print("用户：", question)
    print("-" * 60)

    answer, messages = run_agent(question)

    print("-" * 60)
    print("Curio：", answer)
    print(f"\n[调试] 本轮共 {len(messages)} 条消息")


if __name__ == "__main__":
    main()