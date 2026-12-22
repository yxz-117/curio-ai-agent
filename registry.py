"""工具注册表：注册工具、生成模型可读的 schema、执行工具。

设计要点：
1. 用装饰器注册，新增工具只改业务文件，不改 core.py。
2. schema 和函数写在同一个地方，不会出现"文档和实现对不上"。
3. 任何工具异常都转成 {"error": ...} 返回给模型，不让 Agent 崩掉。
"""

_REGISTRY = {}


def tool(name, description, parameters):
    """把 Python 函数注册成模型可调用的工具。"""

    def decorator(func):
        _REGISTRY[name] = {
            "func": func,
            "schema": {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": parameters,
                },
            },
        }
        return func

    return decorator


def get_tools_schema():
    """导出全部工具的 schema，传给模型。"""
    return [item["schema"] for item in _REGISTRY.values()]


def execute(name, args):
    """按名字执行工具，返回 dict。永不抛异常。"""
    item = _REGISTRY.get(name)
    if item is None:
        return {"error": f"未知工具：{name}"}
    try:
        result = item["func"](**args)
    except TypeError as exc:
        return {"error": f"工具参数不匹配：{exc}"}
    except Exception as exc:
        return {"error": f"工具执行失败：{exc}"}
    return result if isinstance(result, dict) else {"result": result}


def list_tool_names():
    return list(_REGISTRY.keys())