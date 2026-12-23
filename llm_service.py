"""统一调用 GLM 的地方：模型只有一个出口，以后换模型只改这个文件。"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

BASE_URL = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
MODEL = os.getenv("MODEL_NAME", "glm-4.5-flash")

_client = None


def get_client():
    """客户端只建一次，复用连接。"""
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("ZHIPU_API_KEY"), base_url=BASE_URL)
    return _client


def chat(messages, tools=None, temperature=0.3):
    """调一次模型，返回 message 对象（含 content 和 tool_calls）。"""
    kwargs = {"model": MODEL, "messages": messages, "temperature": temperature}
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    resp = get_client().chat.completions.create(**kwargs)
    return resp.choices[0].message
