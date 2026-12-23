from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

import core


def response(arguments='{}', content=None):
    return NS(content=content, tool_calls=[NS(id="call_1", function=NS(
        name="example", arguments=arguments))])


def test_last_round_gets_summary_without_tools(monkeypatch):
    chat = Mock(side_effect=[response(), NS(content="Saved", tool_calls=None)])
    execute = Mock(return_value={"saved": True})
    monkeypatch.setattr(core, "chat", chat)
    monkeypatch.setattr(core, "execute", execute)
    answer, messages = core.run_agent("start", max_steps=1, verbose=False)
    assert "Saved" in answer
    assert messages[-2]["role"] == "tool"
    assert messages[-1] == {"role": "assistant", "content": answer}
    assert chat.call_args.kwargs["tools"] is None
    assert chat.call_args.args[0][-2]["role"] == "tool"
    execute.assert_called_once()


@pytest.mark.parametrize("arguments", ["invalid", "[]", "null"])
def test_invalid_json_does_not_execute(monkeypatch, arguments):
    execute = Mock()
    monkeypatch.setattr(core, "execute", execute)
    monkeypatch.setattr(core, "chat", Mock(side_effect=[
        response(arguments), NS(content="Invalid parameters", tool_calls=None)]))
    _, messages = core.run_agent("start", max_steps=2, verbose=False)
    execute.assert_not_called()
    assert '"error"' in messages[-2]["content"]


def test_summary_failure_preserves_results(monkeypatch):
    monkeypatch.setattr(core, "execute", Mock(return_value={"saved": True}))
    monkeypatch.setattr(core, "chat", Mock(side_effect=[response(), RuntimeError()]))
    answer, messages = core.run_agent("start", max_steps=1, verbose=False)
    assert messages[-2]["role"] == "tool"
    assert "失败" in answer


def test_zero_rounds_rejected():
    with pytest.raises(ValueError):
        core.run_agent("start", max_steps=0)


def test_direct_reply_skips_tool_execution(monkeypatch):
    execute = Mock()
    chat = Mock(return_value=NS(content="Hello", tool_calls=None))
    monkeypatch.setattr(core, "execute", execute)
    monkeypatch.setattr(core, "chat", chat)
    answer, messages = core.run_agent("hi", verbose=False)
    assert answer == "Hello"
    assert messages[-1]["content"] == "Hello"
    execute.assert_not_called()
    chat.assert_called_once()
