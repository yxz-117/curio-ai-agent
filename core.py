"""Curio Agent 主循环。

流程：用户消息 -> 模型 -> (要工具?) -> 执行工具 -> 结果回给模型 -> ... -> 最终回答
max_steps 是安全阀，防止模型无限要工具导致费用失控。
"""

import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from registry import execute, get_tools_schema

load_dotenv()

client = OpenAI(
    api_key=os.getenv("ZHIPU_API_KEY"),
    base_url="https://open.bigmodel.cn/api/paas/v4/",
)
MODEL = os.getenv("MODEL_NAME", "glm-4.5-flash")

SYSTEM_PROMPT = """你是 Curio，一个把模糊想法变成可执行项目的 AI 助手。

规则：
1. 需要项目或任务数据时，必须调用工具查询，不得凭空编造。
2. 可以连续调用多个工具：先看上一个结果，再决定下一步。
3. 工具返回 error 时，如实告诉用户，并给出下一步建议。
4. 用简洁中文回答，需要时用列表。"""


def _assistant_turn(msg):
    """把模型这一轮回复整理成可回写的消息（含 tool_calls）。"""
    turn = {"role": "assistant", "content": msg.content or ""}
    if msg.tool_calls:
        turn["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in msg.tool_calls
        ]
    return turn


def run_agent(user_message, messages=None, max_steps=6, verbose=True):
    """跑一轮对话，返回 (最终回答, 完整消息列表)。"""
    if messages is None:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

    for step in range(1, max_steps + 1):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=get_tools_schema(),
            tool_choice="auto",
        )
        msg = response.choices[0].message
        messages.append(_assistant_turn(msg))

        if not msg.tool_calls:
            if verbose:
                print(f"[step {step}] 模型决定直接回答")
            return msg.content, messages

        if verbose:
            print(f"[step {step}] 模型要求调用：{[tc.function.name for tc in msg.tool_calls]}")

        for tc in msg.tool_calls:
            name = tc.function.name
            raw_args = tc.function.arguments or "{}"
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                args = {}
                result = {"error": "工具参数不是合法 JSON"}
            else:
                result = execute(name, args)

            if verbose:
                print(f"          {name}({args}) -> {json.dumps(result, ensure_ascii=False)}")

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

    if verbose:
        print(f"[警告] 达到最大步数 {max_steps}，强制结束")
    return "这次任务步骤太多，我先停下。请把需求拆小一点再试。", messages