"""Test setup: a fake LLM so the full LangGraph pipeline runs without a Groq key."""
import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("GROQ_API_KEY", "test-key")  # ChatGroq needs a value at import time

from agent import graph  # noqa: E402
from agent.states import File, ImplementationTask, Plan, TaskPlan  # noqa: E402

FAKE_PLAN = Plan(
    name="Todo App",
    description="A simple todo list",
    techstack="HTML, CSS, JavaScript",
    features=["Add tasks", "Delete tasks"],
    files=[File(path="index.html", purpose="markup"), File(path="script.js", purpose="logic")],
)
FAKE_TASKS = TaskPlan(
    implementation_steps=[
        ImplementationTask(filepath="index.html", task_description="Create the page"),
        ImplementationTask(filepath="script.js", task_description="Add task logic"),
    ]
)


class FakeLLM:
    """Mimics the two ChatGroq calls the graph makes."""

    def __init__(self, fail=False):
        self.fail = fail

    def with_structured_output(self, schema):
        result = FAKE_PLAN if schema is Plan else FAKE_TASKS.model_copy(deep=True)
        return SimpleNamespace(invoke=lambda _prompt: result)

    def invoke(self, messages):
        if self.fail:
            raise RuntimeError("LLM unavailable")
        user = messages[-1]["content"]
        filename = "index.html" if "File to write: index.html" in user else "script.js"
        return SimpleNamespace(content=f"// generated {filename}")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CODECRAFT_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("CODECRAFT_RUNS_DIR", str(tmp_path / "runs"))
    monkeypatch.setattr(graph, "llm", FakeLLM())
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as c:
        yield c
