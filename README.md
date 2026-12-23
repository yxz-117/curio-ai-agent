# Curio

Turn Your Ideas Into Reality.

Curio 是将想法转化为项目和任务的 AI Agent 工作空间，使用智谱 GLM 的 OpenAI 兼容接口、FastAPI、SQLite 和原生 HTML/JavaScript。

## 产品截图

![Curio 工作空间](docs/screenshot.png)

## 功能与适用范围

- 自然语言创建项目、添加任务和查询任务，支持多轮工具调用及执行记录。
- 项目详情、任务状态修改、进度显示、Markdown 导出。
- SQLite 保存项目、任务和对话；同一浏览器配置文件刷新后沿用会话。
- 达到工具调用轮数上限后，禁用工具请求最终总结，并标注执行上限。

这是本地个人演示应用。浏览器使用 localStorage 保存随机 UUID，聊天和历史接口要求显式提供该 ID，不再回退到共享的 `default` 会话。旧 `default` 历史保留在数据库中，不自动归属任一新浏览器。清除浏览器存储会创建新会话；同一配置文件的标签页共享会话。

会话 ID 不是身份验证。项目、任务、导出仍为全局共享；知道会话 ID 的调用者可访问相应历史。没有登录或资源权限控制，不能作为已支持多用户的产品公开部署。请仅绑定 `127.0.0.1`。

## 安装运行（PowerShell）

需要 Python 3.10+。在项目根目录运行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

在本机填写 `ZHIPU_API_KEY`，`MODEL_NAME` 默认示例为 `glm-4.5-flash`。`ZHIPU_BASE_URL` 可选，默认 `https://open.bigmodel.cn/api/paas/v4/`。不要提交 `.env` 或将密钥写进日志、截图。已有虚拟环境可跳过创建步骤；已有 `.env` 不会被覆盖。

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

预期终端显示 `Application startup complete`。打开 http://127.0.0.1:8000 ，接口文档位于 http://127.0.0.1:8000/docs 。端口占用时改用 `--port 8001`。

数据库默认是项目根目录的 `curio.db`，首次导入工具时自动建表。可用环境变量 `CURIO_DB_PATH` 指向另一数据库文件，父目录必须存在。备份数据库前先停止服务。

## 系统架构

```text
index.html -> FastAPI main.py -> core.py Agent Loop -> llm_service.py -> GLM
                                   |
                              registry.py
                                   |
                             project_tools.py
                                   |
                             memory.py / SQLite
```

模型返回 Function Calling 参数；注册器找到对应 Python 函数；执行结果以 `role=tool` 和对应 `tool_call_id` 回传模型，直到模型直接回答。`max_steps` 限制的是模型工具调用轮数，每轮可能有多个工具调用；达到上限后额外发起一次无工具的总结请求。非法 JSON 参数不执行工具；工具异常以错误结果返回，供模型解释。最终总结失败时保留工具结果并返回失败提示。

`memory.py` 保存消息和业务数据；`main.py` 提供聊天、历史、项目详情、任务状态、导出与健康检查接口。聊天响应中的 trace 仅包含当前请求新产生的工具记录。

## 自动化测试

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

测试使用临时 SQLite 数据库，模型调用通过替身验证，不消耗 API 额度，也不证明真实 GLM 连通。覆盖工具注册及异常、项目和任务持久化、状态修改、导出、会话隔离、参数校验、数据库异常、最后一轮工具结果总结及总结失败。

## 真实模型验收

启动服务后输入：

> 我想在 7 天内制作一部关于数学和宇宙的 AI 短片。请创建项目，拆成 5 个具体任务，包含优先级并按制作流程安排。

核对模型返回、create_project 和 add_task 执行记录、项目及 5 个任务。修改一个任务状态，确认进度更新；刷新后确认项目、任务状态及历史存在；导出 Markdown 核对内容。用另一浏览器配置文件验证对话历史不混用（项目仍共享）。真实 API 成功与否以本机执行结果为准。

## 来源与改造

Curio 的 Agent 实现学习参考了 GitHub 用户 [hongchenzhijin](https://github.com/hongchenzhijin) 的 [easiestAIagent-calculator](https://github.com/hongchenzhijin/easiestAIagent-calculator) 项目，具体参考文件为 [`agent.py`](https://github.com/hongchenzhijin/easiestAIagent-calculator/blob/main/agent.py)。感谢原作者提供的学习示例。

Curio 将应用场景扩展为项目管理工作空间，实现了独立的工具注册模块、多步骤 Agent Loop、项目与任务管理工具、SQLite 持久化、FastAPI 接口、Web 界面、任务状态修改、Markdown 导出、浏览器对话会话隔离及自动化测试。

## 仓库简介

GitHub About 的目标 Description：

```text
An AI Agent workspace that transforms ideas into actionable projects and tasks.
```

该字段属于 GitHub 仓库元数据，修改 README 不会同步修改 About。仓库所有者可在主页 About 设置中更新，或在已通过 `gh auth login` 登录的终端运行 `powershell -File scripts/update-about.ps1`。脚本也支持从现有 `GH_TOKEN` 或 `GITHUB_TOKEN` 环境变量读取凭据，不输出令牌。

## 本机验证记录

2026-12-23：自动化测试通过；另使用真实 GLM 和 Edge 浏览器完成创建项目、5 个任务、工具记录、修改状态、刷新后进度及历史持久化、Markdown 下载、独立浏览器会话隔离和移动端无横向溢出的验证。真实模型测试使用临时数据库，不写入现有 `curio.db`；上方截图来自该次运行。此记录仅代表当次测试，不保证后续 API 服务可用性。
