import shutil

import pytest

from agent.tools import write_file
from agent.validation import align_steps_with_plan, clean_code_output, review_project
from conftest import make_plan, make_task_plan

# ---------------------------------------------------------------- clean_code_output


@pytest.mark.parametrize("reply, filepath, expected", [
    ("```python\nprint('hi')\n```", "a.py", "print('hi')\n"),
    ("```\nbody{}\n```", "style.css", "body{}\n"),
    ("Here is the file:\n```js\nlet x = 1;\n```\nHope it helps!", "s.js", "let x = 1;\n"),
    ("body { color: red; }", "style.css", "body { color: red; }\n"),
    # Code blocks inside a README are real content and must survive
    ("# App\n\n```bash\npip install x\n```\nDone", "README.md", "# App\n\n```bash\npip install x\n```\nDone\n"),
    ("```markdown\n# App\n```bash\nrun\n```\n```", "README.md", "# App\n```bash\nrun\n```\n"),
])
def test_clean_code_output(reply, filepath, expected):
    assert clean_code_output(reply, filepath) == expected


# ------------------------------------------------------------ align_steps_with_plan


def test_renamed_file_is_mapped_back_to_plan():
    plan = make_plan(["index.html", "style.css", "script.js"])
    task_plan = make_task_plan(["./index.html", "styles.css", "script.js"])
    fixed = align_steps_with_plan(plan, task_plan)
    assert [s.filepath for s in fixed.implementation_steps] == ["index.html", "style.css", "script.js"]


def test_planned_file_without_step_gets_one():
    plan = make_plan(["index.html", "README.md"])
    fixed = align_steps_with_plan(plan, make_task_plan(["index.html"]))
    assert [s.filepath for s in fixed.implementation_steps] == ["index.html", "README.md"]


def test_truly_new_file_is_added_to_plan():
    plan = make_plan(["index.html"])
    fixed = align_steps_with_plan(plan, make_task_plan(["index.html", "data.json"]))
    assert "data.json" in [s.filepath for s in fixed.implementation_steps]
    assert "data.json" in [f.path for f in plan.files]


# -------------------------------------------------------------------- review_project

WEB = ["index.html", "style.css", "script.js"]


def write_web_project(html, css="body{}", js="console.log(1);"):
    write_file.invoke({"path": "index.html", "content": html})
    write_file.invoke({"path": "style.css", "content": css})
    write_file.invoke({"path": "script.js", "content": js})


def test_clean_project_has_no_problems(project_dir):
    write_web_project(
        '<link rel="stylesheet" href="style.css"><input id="todo-input"><script src="script.js"></script>',
        js="const el = document.getElementById('todo-input');",
    )
    assert review_project(make_plan(WEB), make_task_plan(WEB)) == {}


def test_missing_file_is_reported(project_dir):
    write_file.invoke({"path": "index.html", "content": "<p>hi</p>"})
    problems = review_project(make_plan(WEB), make_task_plan(WEB))
    assert problems["style.css"] == ["The file is missing or empty."]


def test_broken_link_is_reported(project_dir):
    write_web_project('<link rel="stylesheet" href="styles.css"><script src="script.js"></script>')
    problems = review_project(make_plan(WEB), make_task_plan(WEB))
    assert any("styles.css" in p for p in problems["index.html"])


def test_cdn_links_are_not_reported(project_dir):
    write_web_project('<link href="https://cdn.example.com/x.css" rel="stylesheet">'
                      '<link href="style.css" rel="stylesheet"><script src="script.js"></script>')
    assert review_project(make_plan(WEB), make_task_plan(WEB)) == {}


def test_unknown_element_id_is_reported(project_dir):
    write_web_project(
        '<link href="style.css" rel="stylesheet"><input id="todo-input"><script src="script.js"></script>',
        js="document.getElementById('task-input'); document.querySelector('#todo-input');",
    )
    problems = review_project(make_plan(WEB), make_task_plan(WEB))
    assert len(problems["script.js"]) == 1
    assert "#task-input" in problems["script.js"][0]


def test_ids_created_by_script_are_allowed(project_dir):
    write_web_project(
        '<link href="style.css" rel="stylesheet"><script src="script.js"></script>',
        js="const d = document.createElement('div'); d.id = 'box'; document.getElementById('box');",
    )
    assert review_project(make_plan(WEB), make_task_plan(WEB)) == {}


def test_python_syntax_error_is_reported(project_dir):
    write_file.invoke({"path": "main.py", "content": "def f(:\n    pass"})
    problems = review_project(make_plan(["main.py"]), make_task_plan(["main.py"]))
    assert "Python syntax error" in problems["main.py"][0]


def test_invalid_json_is_reported(project_dir):
    write_file.invoke({"path": "data.json", "content": "{'a': 1}"})
    problems = review_project(make_plan(["data.json"]), make_task_plan(["data.json"]))
    assert "Invalid JSON" in problems["data.json"][0]


def test_leftover_fence_is_reported(project_dir):
    write_file.invoke({"path": "main.py", "content": "```python\nx = 1\n```"})
    problems = review_project(make_plan(["main.py"]), make_task_plan(["main.py"]))
    assert any("code fence" in p for p in problems["main.py"])


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_javascript_syntax_error_is_reported(project_dir):
    write_web_project('<link href="style.css" rel="stylesheet"><script src="script.js"></script>',
                      js="function (\n")
    problems = review_project(make_plan(WEB), make_task_plan(WEB))
    assert "JavaScript syntax error" in problems["script.js"][0]
