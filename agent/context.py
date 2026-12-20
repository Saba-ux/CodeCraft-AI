"""Builds the context the coder agent sees for each step.

Replaces the old hardcoded ["index.html", "style.css", "script.js"] loop with:
  - the real list of project files (from the plan, the steps and the disk)
  - a priority order (files the task mentions come first)
  - a size budget so the prompt can't grow without limit
"""
import pathlib
from pathlib import PurePosixPath

from agent.states import Plan, TaskPlan
from agent.tools import list_files, read_file

# File types worth showing to the model as context (skip images, binaries, lock files)
TEXT_EXTENSIONS = {
    ".html", ".htm", ".css", ".scss", ".js", ".jsx", ".mjs", ".ts", ".tsx",
    ".py", ".json", ".md", ".txt", ".toml", ".yml", ".yaml", ".sql", ".ini",
    ".cfg", ".vue", ".svelte", ".sh",
}

MAX_TOTAL_CHARS = 24_000   # total budget for all sibling files together
MAX_FILE_CHARS = 8_000     # cap for any single sibling file


def normalize_path(path: str) -> str:
    """'./src/app.js' -> 'src/app.js', so the same file is never counted twice."""
    p = str(PurePosixPath(path.strip().replace("\\", "/")))
    return p[2:] if p.startswith("./") else p


def is_text_file(path: str) -> bool:
    return pathlib.Path(path).suffix.lower() in TEXT_EXTENSIONS


def known_project_files(plan: Plan, task_plan: TaskPlan) -> list[str]:
    """Every file the project has or will have, in a stable order, without duplicates."""
    paths: list[str] = [normalize_path(f.path) for f in plan.files]

    paths += [normalize_path(step.filepath) for step in task_plan.implementation_steps]

    on_disk = list_files.run(".")
    if on_disk and not on_disk.startswith(("ERROR", "No files found")):
        paths += [normalize_path(p) for p in on_disk.splitlines()]

    return list(dict.fromkeys(paths))  # dedupe, keep order


def file_purposes(plan: Plan) -> dict[str, str]:
    return {normalize_path(f.path): f.purpose for f in plan.files}


def build_file_map(plan: Plan, task_plan: TaskPlan, current_path: str) -> str:
    """A short tree of all files, with their purpose and whether they exist yet."""
    purposes = file_purposes(plan)
    lines = []
    for path in known_project_files(plan, task_plan):
        status = "written" if read_file.run(path) else "not written yet"
        marker = "  <-- YOU ARE WRITING THIS FILE" if path == current_path else ""
        purpose = purposes.get(path, "")
        lines.append(f"- {path} ({status}){': ' + purpose if purpose else ''}{marker}")
    return "\n".join(lines)


def _priority(path: str, task_description: str) -> int:
    """Lower number = shown first. Files the task mentions matter most; README least."""
    name = pathlib.Path(path).name
    if path in task_description or name in task_description:
        return 0
    if name.lower().startswith("readme"):
        return 2
    return 1


def _truncate(content: str, limit: int) -> str:
    if len(content) <= limit:
        return content
    cut = len(content) - limit
    return content[:limit] + f"\n... [truncated {cut} more characters]"


def build_sibling_context(plan: Plan, task_plan: TaskPlan, current_path: str, task_description: str) -> str:
    """Contents of the other already-written files, prioritised and kept under a size budget."""
    candidates = [
        p for p in known_project_files(plan, task_plan)
        if p != current_path and is_text_file(p)
    ]
    candidates.sort(key=lambda p: _priority(p, task_description))

    snippets, used, skipped = [], 0, []
    for path in candidates:
        content = read_file.run(path)
        if not content:
            continue  # not written yet; the file map already says so
        room = MAX_TOTAL_CHARS - used
        if room < 500:
            skipped.append(path)
            continue
        content = _truncate(content, min(MAX_FILE_CHARS, room))
        snippets.append(f"--- {path} ---\n{content}")
        used += len(content)

    if skipped:
        snippets.append("(Left out to save space: " + ", ".join(skipped) + ")")
    return "\n\n".join(snippets) if snippets else "(No other files have been written yet.)"


def build_plan_summary(plan: Plan) -> str:
    features = "\n".join(f"  - {f}" for f in plan.features)
    return (
        f"Project: {plan.name}\n"
        f"Description: {plan.description}\n"
        f"Tech stack: {plan.techstack}\n"
        f"Features:\n{features}"
    )
