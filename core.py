"""Agent 主循环：模型 → 要调工具 → 执行 → 结果回灌 → 继续，直到模型给出最终回答。"""

import json

from llm_service import chat
from memory import new_messages
from prompt import SYSTEM_PROMPT
from registry import execute, get_tools_schema


def _assistant_msg(msg):
    """把模型回复转成能回灌给 API 的 dict（必须带上 tool_calls）。"""
    item = {"role": "assistant", "content": msg.content or ""}
    if getattr(msg, "tool_calls", None):
        item["tool_calls"] = [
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
    return item


def _as_text(result):
    """工具结果统一转成字符串（registry 返回 dict 或 str 都能处理）。"""
    if isinstance(result, str):
        return result
    return json.dumps(result, ensure_ascii=False)


def run_agent(user_message, messages=None, max_steps=6, verbose=True):
    if max_steps < 1:
        raise ValueError("max_steps must be positive")
    msgs = messages if messages is not None else new_messages(SYSTEM_PROMPT, user_message)
    tools = get_tools_schema()

    for step in range(1, max_steps + 1):
        msg = chat(msgs, tools=tools)
        msgs.append(_assistant_msg(msg))

        if not getattr(msg, "tool_calls", None):
            if verbose:
                print(f"[step {step}] 模型决定直接回答")
            return msg.content or "", msgs

        names = [tc.function.name for tc in msg.tool_calls]
        if verbose:
            print(f"[step {step}] 模型要求调用：{names}")

        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = None

            result = (execute(tc.function.name, args) if isinstance(args, dict)
                      else {"error": "工具参数必须是合法 JSON 对象，未执行工具"})
            payload = _as_text(result)

            if verbose:
                print(f"          {tc.function.name}({args}) -> {payload}")

            msgs.append(
                {"role": "tool", "tool_call_id": tc.id, "content": payload}
            )

    # The final request has no tools and only summarizes recorded results.
    try:
        summary = chat(msgs + [{"role": "system", "content":
            "工具调用轮数已达上限。根据已有结果总结已完成和未完成事项，不要声称未执行的操作已完成。"}], tools=None)
        answer = summary.content or "模型未提供总结，请检查执行记录中的已完成事项。"
    except Exception:
        answer = "最终总结请求失败；已执行的工具不会重试，请检查执行记录。"
    answer += "\n（已达到工具调用轮数上限，本轮停止执行工具。）"
    msgs.append({"role": "assistant", "content": answer})
    return answer, msgs
