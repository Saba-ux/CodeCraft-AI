from agent.context import (
    MAX_FILE_CHARS,
    build_file_map,
    build_plan_summary,
    build_sibling_context,
    known_project_files,
    normalize_path,
)
from agent.tools import write_file
from conftest import make_plan, make_task_plan


def test_normalize_path():
    assert normalize_path("./app/main.py") == "app/main.py"
    assert normalize_path("app\\main.py") == "app/main.py"
    assert normalize_path(" style.css ") == "style.css"
    assert normalize_path(".env.example") == ".env.example"  # a leading dot in a name stays


def test_known_files_from_plan_steps_and_disk_without_duplicates(project_dir):
    plan = make_plan(["./app/models.py", "app/main.py"])
    task_plan = make_task_plan(["app/models.py", "app/main.py", "requirements.txt"])
    write_file.invoke({"path": "notes.md", "content": "x"})
    assert known_project_files(plan, task_plan) == [
        "app/models.py", "app/main.py", "requirements.txt", "notes.md",
    ]


def test_non_web_project_gets_context(project_dir):
    """The old code only looked at index.html/style.css/script.js."""
    plan = make_plan(["app/models.py", "app/main.py"])
    task_plan = make_task_plan(["app/models.py", "app/main.py"])
    write_file.invoke({"path": "app/models.py", "content": "class Post: ..."})
    context = build_sibling_context(plan, task_plan, "app/main.py", "routes")
    assert "--- app/models.py ---" in context
    assert "class Post" in context


def test_file_map_marks_status_and_current_file(project_dir):
    plan = make_plan(["index.html", "script.js"])
    task_plan = make_task_plan(["index.html", "script.js"])
    write_file.invoke({"path": "index.html", "content": "<html></html>"})
    file_map = build_file_map(plan, task_plan, "script.js")
    assert "- index.html (written): purpose of index.html" in file_map
    assert "- script.js (not written yet): purpose of script.js  <-- YOU ARE WRITING THIS FILE" in file_map


def test_long_files_are_truncated(project_dir):
    plan = make_plan(["index.html", "script.js"])
    task_plan = make_task_plan(["index.html", "script.js"])
    write_file.invoke({"path": "index.html", "content": "x" * (MAX_FILE_CHARS + 5000)})
    context = build_sibling_context(plan, task_plan, "script.js", "logic")
    assert "[truncated 5000 more characters]" in context
    assert len(context) < MAX_FILE_CHARS + 200


def test_files_named_in_task_come_first(project_dir):
    plan = make_plan(["README.md", "a.py", "b.py", "main.py"])
    task_plan = make_task_plan(["README.md", "a.py", "b.py", "main.py"])
    for name in ("README.md", "a.py", "b.py"):
        write_file.invoke({"path": name, "content": f"# {name}"})
    context = build_sibling_context(plan, task_plan, "main.py", "import helpers from b.py")
    assert context.index("--- b.py ---") < context.index("--- a.py ---") < context.index("--- README.md ---")


def test_plan_summary_lists_features():
    summary = build_plan_summary(make_plan(["index.html"], name="Calc"))
    assert "Project: Calc" in summary and "  - one feature" in summary
