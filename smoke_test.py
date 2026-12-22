import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("ZHIPU_API_KEY", "").strip()
model = os.getenv("MODEL_NAME", "glm-4.5-flash").strip()
base_url = "https://open.bigmodel.cn/api/paas/v4/"

print("base_url =", base_url)
print("model    =", model)
print("api_key  =", (api_key[:4] + "******") if api_key else "未设置")

if not api_key:
    raise SystemExit("错误：.env 里没读到 ZHIPU_API_KEY")

client = OpenAI(api_key=api_key, base_url=base_url)

try:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "你好，请介绍一下你自己。"}],
    )
except Exception as e:
    print("\n[调用失败]", type(e).__name__)
    print(e)
    raise SystemExit(1)

print("\n[接口] chat.completions.create")
print("[响应里的 model 字段]", getattr(resp, "model", "（无）"))
print("\n===== GLM 返回 =====")
print(resp.choices[0].message.content)