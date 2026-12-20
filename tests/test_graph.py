"""Runs the whole LangGraph pipeline with a fake LLM."""
import pytest

import agent.graph as graph
from agent.states import Plan
from conftest import make_plan, make_task_plan

FILES = ["index.html", "style.css", "script.js"]
GOOD_HTML = '<link rel="stylesheet" href="style.css"><input id="todo-input"><script src="script.js"></script>'


@pytest.fixture
def fake_llm(monkeypatch):
    """Replace both LLM helpers. `calls` records (file, was_a_fix) for every code request."""
    state = {"calls": [], "js_always_wrong": False, "architect_files": ["index.html", "styles.css", "script.js"]}

    def fake_structured(schema, prompt, attempts=3):
        if schema is Plan:
            return make_plan(FILES, name="Todo")
        return make_task_plan(state["architect_files"], contract="#todo-input")

    def fake_code(system_prompt, user_prompt, filepath):
        is_fix = "Problems found" in user_prompt
        state["calls"].append((filepath, is_fix))
        if filepath == "index.html":
            return GOOD_HTML
        if filepath == "style.css":
            return "```css\nbody{color:red}\n```"
        good = is_fix and not state["js_always_wrong"]
        return "```js\ndocument.getElementById('%s');\n```" % ("todo-input" if good else "task-input")

    monkeypatch.setattr(graph, "ask_structured", fake_structured)
    monkeypatch.setattr(graph, "ask_code", lambda s, u, f: graph.clean_code_output(fake_code(s, u, f), f))
    return state


def run(prompt="todo app"):
    return graph.agent.invoke({"user_prompt": prompt}, {"recursion_limit": 100})


def test_pipeline_writes_reviews_and_fixes(project_dir, fake_llm):
    result = run()

    # The architect's "styles.css" was mapped back to the planned "style.css"
    assert [s.filepath for s in result["task_plan"].implementation_steps] == FILES
    # Fences were stripped before saving
    assert (project_dir / "style.css").read_text() == "body{color:red}\n"
    # The wrong id was caught, and only script.js was rewritten
    assert fake_llm["calls"] == [
        ("index.html", False), ("style.css", False), ("script.js", False), ("script.js", True),
    ]
    assert "todo-input" in (project_dir / "script.js").read_text()
    assert result["problems"] == {}
    assert result["fix_round"] == 1
    assert result["plan"].name == "Todo"


def test_fixer_stops_after_max_rounds(project_dir, fake_llm, monkeypatch):
    monkeypatch.setattr(graph, "MAX_FIX_ROUNDS", 2)
    fake_llm["js_always_wrong"] = True
    result = run()
    assert result["fix_round"] == 2
    assert "script.js" in result["problems"]  # reported, not hidden
    assert sum(1 for f, fix in fake_llm["calls"] if fix) == 2


def test_fixer_can_be_switched_off(project_dir, fake_llm, monkeypatch):
    monkeypatch.setattr(graph, "MAX_FIX_ROUNDS", 0)
    fake_llm["js_always_wrong"] = True
    result = run()
    assert result.get("fix_round", 0) == 0
    assert all(not fix for _, fix in fake_llm["calls"])


def test_ask_structured_retries_then_fails(monkeypatch):
    attempts = []

    class FailingLLM:
        def with_structured_output(self, schema):
            return self

        def invoke(self, prompt):
            attempts.append(1)
            raise ValueError("bad JSON")

    monkeypatch.setattr(graph, "llm", FailingLLM())
    with pytest.raises(ValueError, match="after 3 attempts"):
        graph.ask_structured(Plan, "prompt")
    assert len(attempts) == 3
