import sqlite3
from uuid import uuid4

import pytest


def test_project_workflow(client, db):
    from project_tools import create_project, add_task

    pid = create_project("Film")["project_id"]
    tid = add_task(pid, "Write script", priority="high")["task_id"]
    assert client.get("/api/projects").json()[0]["id"] == pid
    assert client.get(f"/api/projects/{pid}").json()["tasks"][0]["id"] == tid
    assert client.get(f"/api/projects/{pid}/tasks").json()[0]["status"] == "todo"
    assert client.patch(f"/api/tasks/{tid}", json={"status": "done"}).status_code == 200
    assert client.get(f"/api/projects/{pid}").json()["tasks"][0]["status"] == "done"
    export = client.get(f"/api/projects/{pid}/export")
    assert export.status_code == 200
    assert "- [x] (high) Write script" in export.text
    assert "attachment" in export.headers["content-disposition"]
    assert client.patch(f"/api/tasks/{tid}", json={"status": "bad"}).status_code == 400


@pytest.mark.parametrize("path", ["/api/projects/999", "/api/projects/999/export"])
def test_missing_project(client, path):
    assert client.get(path).status_code == 404


def test_invalid_requests(client):
    assert client.patch("/api/tasks/999", json={"status": "done"}).status_code == 404
    assert client.get("/api/session/messages").status_code == 422
    assert client.get("/api/session/messages?session_id=default").status_code == 422
    for body in [{"message": "hi"}, {"message": " ", "session_id": str(uuid4())}]:
        assert client.post("/api/chat", json=body).status_code == 422


def test_chat_sessions_persist_separately(client, monkeypatch):
    import main

    def fake_agent(text, messages, **kwargs):
        messages.append({"role": "assistant", "content": "reply: " + text})
        return messages[-1]["content"], messages

    monkeypatch.setattr(main, "run_agent", fake_agent)
    first, second = str(uuid4()), str(uuid4())
    for sid, text in [(first, "First"), (second, "Second")]:
        result = client.post("/api/chat", json={"message": text, "session_id": sid})
        assert result.status_code == 200
        assert result.json()["answer"] == "reply: " + text
    history = client.get("/api/session/messages", params={"session_id": first}).json()
    assert [item["text"] for item in history] == ["First", "reply: First"]
    assert client.get("/api/session/messages", params={"session_id": str(uuid4())}).json() == []


def test_database_error_is_honest(client, monkeypatch):
    import main

    def fail():
        raise sqlite3.OperationalError("test")

    monkeypatch.setattr(main, "get_conn", fail)
    response = client.get("/api/projects")
    assert response.status_code == 503
    assert "此前步骤可能已经保存" in response.json()["detail"]


def test_response_trace_only_contains_current_turn(client, monkeypatch, db):
    import main

    sid = str(uuid4())
    db.save_message(sid, {"role": "assistant", "content": "", "tool_calls": [{
        "id": "old", "type": "function", "function": {"name": "old_tool", "arguments": "{}"}}]})
    db.save_message(sid, {"role": "tool", "tool_call_id": "old", "content": "{}"})
    db.save_message(sid, {"role": "assistant", "content": "previous result"})

    def fake_agent(text, messages, **kwargs):
        messages.append({"role": "assistant", "content": "new reply"})
        return "new reply", messages

    monkeypatch.setattr(main, "run_agent", fake_agent)
    result = client.post("/api/chat", json={"message": "next", "session_id": sid})
    assert result.json()["trace"] == []
