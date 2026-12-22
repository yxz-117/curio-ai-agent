 # Curio

 **Turn Your Ideas Into Reality. **

An AI agent workspace that turns vague ideas into executable projects.

You describe a goal in natural language; the agent understands it, breaks it

into tasks, and calls Python tools to persist projects and tasks, then shows

everything in a web UI.

 ## Status

Early development. Built as a portfolio project for an Agent engineer role.

 ## Tech stack

 - Python

 - Zhipu GLM (OpenAI-compatible Chat Completions API)

 - Function Calling / Tool Calling

 - FastAPI + SQLite

 - HTML / CSS / JavaScript

 ## Reference

Inspired by  [easiestAIagent-calculator](https://github.com/hongchenzhijin/easiestAIagent-calculator):

the general agent-loop and tool-calling structure. This repository is a

from-scratch restructuring into a project-planning agent; the original

project's files are not copied, and its calculator/GUI code is not used.

 ## Setup

1. `python -m venv .venv`

2. .venv/Scripts/Activate.ps1

3. `pip install -r requirements.txt`

4. Copy `.env.example` to `.env`, then fill in your own API key

5. `python smoke_test.py`

