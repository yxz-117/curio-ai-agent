import registry


def test_register_schema_and_execute(monkeypatch):
    monkeypatch.setattr(registry, "_REGISTRY", {})

    @registry.tool("echo", "Echo", {"type": "object"})
    def echo(value):
        return value

    assert registry.list_tool_names() == ["echo"]
    assert registry.get_tools_schema()[0]["function"]["name"] == "echo"
    assert registry.execute("echo", {"value": 5}) == {"result": 5}
    assert "error" in registry.execute("echo", {})
    assert "error" in registry.execute("unknown", {})


def test_tool_failure_returns_error(monkeypatch):
    monkeypatch.setattr(registry, "_REGISTRY", {})

    @registry.tool("fail", "Failure", {})
    def fail():
        raise ValueError("test failure")

    assert "error" in registry.execute("fail", {})
