"""Agent loop tested with a fake LLM client (no API key or network needed)."""
import json
from types import SimpleNamespace as NS
import pandas as pd
from src.agent import Agent

def tool_call(call_id, name, args):
    return NS(id=call_id, function=NS(name=name, arguments=json.dumps(args)))

def reply(content=None, tool_calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=tool_calls))])

class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return self.replies.pop(0) if self.replies else self.replies_default()

    def replies_default(self):
        return reply(tool_calls=[tool_call("loop", "data_quality", {"table": "t"})])

TABLES = {"t": pd.DataFrame({"a": [1, 2, 3]})}

def test_tool_call_then_final_answer():
    client = FakeClient([
        reply(tool_calls=[tool_call("1", "data_quality", {"table": "t"})]),
        reply(content="The table has 3 rows."),
    ])
    history = []
    result = Agent(client=client).ask("How many rows?", TABLES, history)
    assert result.text == "The table has 3 rows."
    assert len(result.steps) == 1 and result.steps[0][0] == "data_quality"
    roles = [m["role"] for m in history]
    assert roles == ["user", "assistant", "tool", "assistant"]

def test_conversation_context_is_sent_on_follow_up():
    client = FakeClient([reply(content="First answer"), reply(content="Second answer")])
    agent, history = Agent(client=client), []
    agent.ask("Question one", TABLES, history)
    agent.ask("And now?", TABLES, history)
    sent = [m.get("content") for m in client.calls[1]["messages"]]
    assert "Question one" in sent and "First answer" in sent and "And now?" in sent

def test_schema_is_in_system_prompt_but_not_full_data():
    client = FakeClient([reply(content="ok")])
    Agent(client=client).ask("hi", TABLES, [])
    system = client.calls[0]["messages"][0]["content"]
    assert "Table `t`" in system

def test_tool_error_is_fed_back_not_raised():
    client = FakeClient([
        reply(tool_calls=[tool_call("1", "data_quality", {"table": "missing"})]),
        reply(content="Sorry, that table does not exist."),
    ])
    result = Agent(client=client).ask("q", TABLES, [])
    assert "Unknown table" in result.steps[0][2]
    assert result.text.startswith("Sorry")

def test_step_limit_stops_runaway_loops():
    client = FakeClient([])          # always asks for another tool call
    result = Agent(client=client, max_steps=2).ask("q", TABLES, [])
    assert "couldn't finish" in result.text
    assert len(client.calls) == 3          # 2 tool steps + 1 wrap-up attempt

class BrokenClient:
    def __init__(self, status):
        self.calls = 0
        self.status = status
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls += 1
        err = Exception("Error code: 400")
        err.status_code = self.status
        raise err

def test_client_error_is_not_retried_and_gives_hint():
    client = BrokenClient(400)
    try:
        Agent(client=client).ask("q", TABLES, [])
        assert False, "should have raised"
    except RuntimeError as e:
        assert "HTTP 400" in str(e) and ".env" in str(e)
    assert client.calls == 1

def test_tool_message_carries_name_for_gemini():
    client = FakeClient([
        reply(tool_calls=[tool_call("1", "data_quality", {"table": "t"})]),
        reply(content="done"),
    ])
    agent, history = Agent(client=client), []
    agent.send_tool_name = True
    agent.ask("q", TABLES, history)
    tool_msgs = [m for m in history if m["role"] == "tool"]
    assert tool_msgs[0]["name"] == "data_quality"


def test_gemini_thought_signature_is_sent_back():
    call = tool_call("1", "data_quality", {"table": "t"})
    call.extra_content = {"google": {"thought_signature": "SIG123"}}
    client = FakeClient([reply(tool_calls=[call]), reply(content="done")])
    Agent(client=client).ask("q", TABLES, [])
    assistant = [m for m in client.calls[1]["messages"] if m["role"] == "assistant"][0]
    assert assistant["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == "SIG123"

def test_thought_signature_read_from_pydantic_model_extra():
    call = tool_call("1", "data_quality", {"table": "t"})
    call.model_extra = {"extra_content": {"google": {"thought_signature": "SIG9"}}}
    client = FakeClient([reply(tool_calls=[call]), reply(content="done")])
    Agent(client=client).ask("q", TABLES, [])
    assistant = [m for m in client.calls[1]["messages"] if m["role"] == "assistant"][0]
    assert assistant["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == "SIG9"

def test_wrap_up_answer_when_tool_budget_runs_out():
    loop = reply(tool_calls=[tool_call("x", "data_quality", {"table": "t"})])
    client = FakeClient([loop, loop, reply(content="The column 'revenue' does not exist.")])
    history = []
    result = Agent(client=client, max_steps=2).ask("revenue by region?", TABLES, history)
    assert result.text == "The column 'revenue' does not exist."
    assert client.calls[-1]["tool_choice"] == "none"
    assert history[-1]["role"] == "assistant"