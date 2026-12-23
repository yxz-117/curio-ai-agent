# Curio — AI Agent 项目管理工作空间

> 基于大模型 Agent 的自然语言项目拆解工具，一句话想法自动生成项目与任务清单。

## 项目介绍
Curio 是一个轻量 AI Agent 应用，用户用自然语言描述目标，Agent 自主调用工具，完成项目创建、任务拆解，支持查看、修改任务状态，导出 Markdown 计划。无需手动建任务，由大模型自主规划多步骤工具调用。

## 产品截图
（这里放你的页面截图，截图命名放到 repo 里，例如 `screenshot.png`）
![Curio 界面](screenshot.png)

## 核心功能
- ✅ 自然语言对话，Agent 自主判断并调用工具
- ✅ 创建项目、拆解任务，自动分配优先级
- ✅ 项目列表、项目详情查看
- ✅ 修改任务状态：todo / doing / done
- ✅ 项目计划导出 Markdown
- ✅ 对话历史持久化保存
- ✅ 异常容错：不存在项目、数据库只读等场景友好报错

## 技术栈
- 后端：Python、FastAPI
- Agent：大模型 + 自定义工具注册、多步工具调用
- 数据库：SQLite（本地持久化）
- 前端：原生 HTML / CSS / JavaScript
- 部署运行：uvicorn

## 系统架构