import json
import os
import time
from dataclasses import dataclass, field
from dotenv import load_dotenv
from .data_loader import schema_summary
from .logger import get_logger
from .tools import TOOL_SPECS, ToolBox

load_dotenv()
log = get_logger("agent")

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-3.6-flash"   # gemini-2.0-flash was shut down on 1 June 2026
MAX_HISTORY = 40
SYSTEM_PROMPT = """You are an expert data analyst.
Rules:
- Use the tools to get every number. Never guess or invent values.
- Write DuckDB SQL. If a tool returns an error, read it and fix the query.
- For trends over time, group by month with strftime/date_trunc and plot a line chart.
- When asked for code, show the SQL and the equivalent Pandas snippet in code blocks.
- Finish every answer with: (1) the direct answer, (2) a short business insight,
  (3) a 'Reasoning' section explaining how you got there.
- When flagging anomalies, explain why each was flagged.
- If the question needs a table or column that does not exist, do not keep guessing.
  After at most two attempts, tell the user exactly what is missing and list the
  available tables and columns.

The user's data:
"""


@dataclass
class AgentResult:
    text: str
    steps: list = field(default_factory=list)   # (tool_name, args, result)
    figs: list = field(default_factory=list)


def _trim(history: list, limit: int = MAX_HISTORY) -> list:
    """Keep recent context, starting at a user message so tool-call pairs stay intact."""
    if len(history) <= limit:
        return history
    recent = history[-limit:]
    for i, m in enumerate(recent):
        if m["role"] == "user":
            return recent[i:]
    return recent


def _friendly_error(e: Exception) -> str:
    """Turn an API error into a message the user can act on."""
    status = getattr(e, "status_code", None)
    detail = str(e)
    body = getattr(getattr(e, "response", None), "text", "")
    if body and body not in detail:
        detail += f" | {body}"
    detail = detail[:400]
    if status in (401, 403):
        hint = "Check LLM_API_KEY in your .env file, then restart the app."
    elif status == 400:
        hint = "The request was rejected. Read the details below (a wrong key or model in .env is a common cause)."
    elif status == 404:
        hint = "Model not found. Set LLM_MODEL in .env to a current model name."
    elif status == 429:
        hint = "Rate limit reached. Wait a minute and try again."
    else:
        hint = "Please try again."
    return f"LLM request failed (HTTP {status}). {hint}\nDetails: {detail}"


def _extra_content(tool_call):
    """Gemini 3 puts a 'thought_signature' in tool_call.extra_content. It must be echoed back."""
    extra = getattr(tool_call, "extra_content", None)
    if extra is None:
        extra = (getattr(tool_call, "model_extra", None) or {}).get("extra_content")
    return extra


def _message_to_dict(msg) -> dict:
    entry = {"role": "assistant", "content": msg.content or ""}
    if msg.tool_calls:
        calls = []
        for tc in msg.tool_calls:
            call = {"id": tc.id, "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
            extra = _extra_content(tc)
            if extra:
                call["extra_content"] = extra      # keeps thought_signature
            calls.append(call)
        entry["tool_calls"] = calls
    return entry


class Agent:
    def __init__(self, client=None, model: str = None, max_steps: int = 6):
        self.model = model or os.getenv("LLM_MODEL", DEFAULT_MODEL)
        self.max_steps = max_steps
        self.send_tool_name = "generativelanguage" in os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL)
        self.client = client or self._make_client()

    @staticmethod
    def _make_client():
        key = os.getenv("LLM_API_KEY")
        if not key:
            raise RuntimeError("LLM_API_KEY is not set. Add it to your .env file and restart.")
        from openai import OpenAI
        return OpenAI(api_key=key, base_url=os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL))

    def _complete(self, messages: list, force_text: bool = False):
        extra = {"tool_choice": "none"} if force_text else {}
        for attempt in range(3):
            try:
                return self.client.chat.completions.create(
                    model=self.model, messages=messages, tools=TOOL_SPECS, **extra)
            except Exception as e:
                status = getattr(e, "status_code", None)
                log.warning("LLM call failed (attempt %d/3, status=%s): %s", attempt + 1, status, e)
                if status in (400, 401, 403, 404) or attempt == 2:
                    raise RuntimeError(_friendly_error(e)) from e
                time.sleep(2 * (attempt + 1))

    def ask(self, question: str, tables: dict, history: list) -> AgentResult:
        """Answer a question. `history` is the running conversation (mutated in place)."""
        start = time.time()
        toolbox = ToolBox(tables)
        history.append({"role": "user", "content": question})
        system = {"role": "system", "content": SYSTEM_PROMPT + schema_summary(tables)}
        steps = []

        for _ in range(self.max_steps):
            msg = self._complete([system] + _trim(history)).choices[0].message
            history.append(_message_to_dict(msg))
            if not msg.tool_calls:
                log.info("answered in %.1fs using %d tool call(s)", time.time() - start, len(steps))
                return AgentResult(msg.content or "", steps, toolbox.figs)

            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                    result = toolbox.call(tc.function.name, args)
                except json.JSONDecodeError:
                    args, result = {}, "Error: tool arguments were not valid JSON."
                steps.append((tc.function.name, args, result))
                tool_msg = {"role": "tool", "tool_call_id": tc.id, "content": result[:6000]}
                if self.send_tool_name:
                    tool_msg["name"] = tc.function.name
                history.append(tool_msg)

        log.warning("tool budget used up after %d steps; asking for a final answer", self.max_steps)
        wrap_up = {"role": "user", "content": (
            "You have used all available tool calls. Using only the results above, answer now. "
            "If the data needed is missing (for example a column or table does not exist), say "
            "exactly what is missing and which tables and columns are available.")}
        try:
            final = self._complete([system] + _trim(history) + [wrap_up], force_text=True)
            text = final.choices[0].message.content
            if text:
                history.append({"role": "assistant", "content": text})
                return AgentResult(text, steps, toolbox.figs)
        except Exception as e:
            log.warning("final wrap-up call failed: %s", e)
        return AgentResult("Sorry, I couldn't finish this analysis. Try rephrasing or "
                           "asking a more specific question.", steps, toolbox.figs)