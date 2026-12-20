"""Checks that run without an LLM: cleaning model output, aligning file names,
and reviewing the generated project for problems a fixer step can repair."""
import ast
import json
import logging
import pathlib
import re
import shutil
import subprocess

from agent.context import known_project_files, normalize_path
from agent.states import File, ImplementationTask, Plan, TaskPlan
from agent.tools import get_project_root, read_file

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 1. Cleaning the coder's reply (issue 8)
# ---------------------------------------------------------------------------

# A whole reply wrapped in one fence: ```lang ... ```  (greedy, so inner fences survive)
_WRAPPED = re.compile(r"^```[^\n`]*\n(.*)\n```\s*$", re.DOTALL)
# Any fenced block, used when the model adds a sentence before or after the code
_ANY_BLOCK = re.compile(r"```[^\n`]*\n(.*?)\n```", re.DOTALL)


def response_text(response) -> str:
    """Model replies are usually a string, but some models return a list of parts."""
    content = response.content
    if isinstance(content, list):
        content = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part) for part in content
        )
    return content or ""


def clean_code_output(text: str, filepath: str) -> str:
    """Remove markdown fences the model was told not to add, for any language."""
    text = text.strip()

    wrapped = _WRAPPED.match(text)
    if wrapped:
        return wrapped.group(1).strip() + "\n"

    # A README is markdown: code blocks inside it are real content, keep them.
    if pathlib.Path(filepath).suffix.lower() in {".md", ".markdown"}:
        return text + "\n"

    # Something like "Here is the file:\n```js ... ```" -> keep the largest code block.
    blocks = _ANY_BLOCK.findall(text)
    if blocks:
        return max(blocks, key=len).strip() + "\n"

    return text + "\n"


# ---------------------------------------------------------------------------
# 2. Making the architect's file names match the planner's (issue 10)
# ---------------------------------------------------------------------------

def align_steps_with_plan(plan: Plan, task_plan: TaskPlan) -> TaskPlan:
    """Map renamed files back to the planner's names, and make sure every planned
    file has a step. Returns a corrected copy of task_plan."""
    planned = [normalize_path(f.path) for f in plan.files]
    planned_set = set(planned)
    steps: list[ImplementationTask] = []

    for step in task_plan.implementation_steps:
        path = normalize_path(step.filepath)
        if path not in planned_set:
            # e.g. architect wrote "styles.css" but the plan says "style.css":
            # reuse a planned file of the same type that has no step yet.
            suffix = pathlib.Path(path).suffix
            used = {s.filepath for s in steps}
            match = next(
                (p for p in planned if pathlib.Path(p).suffix == suffix and p not in used),
                None,
            )
            if match:
                logger.warning("Architect used '%s'; mapped to planned file '%s'", path, match)
                path = match
            else:
                logger.warning("Architect added unplanned file '%s'; adding it to the plan", path)
                plan.files.append(File(path=path, purpose="Added by the architect"))
                planned.append(path)
                planned_set.add(path)
        steps.append(ImplementationTask(filepath=path, task_description=step.task_description))

    stepped = {s.filepath for s in steps}
    for f in plan.files:
        path = normalize_path(f.path)
        if path not in stepped:
            logger.warning("No step for planned file '%s'; adding one", path)
            steps.append(ImplementationTask(
                filepath=path,
                task_description=f"Write the complete {path}. Purpose: {f.purpose}",
            ))
            stepped.add(path)

    return task_plan.model_copy(update={"implementation_steps": steps})


# ---------------------------------------------------------------------------
# 3. Reviewing the generated project (issue 9)
# ---------------------------------------------------------------------------

_HTML_ID = re.compile(r"""\bid\s*=\s*["']([^"']+)["']""")
_JS_ID_REFS = [
    re.compile(r"""getElementById\(\s*["']([\w-]+)["']\s*\)"""),
    re.compile(r"""querySelector(?:All)?\(\s*["']#([\w-]+)["']\s*\)"""),
]
_HTML_LOCAL_REFS = re.compile(
    r"""<(?:link[^>]*\bhref|script[^>]*\bsrc)\s*=\s*["']([^"'#?]+)["']""", re.IGNORECASE
)


def _is_local(ref: str) -> bool:
    return not re.match(r"^(https?:)?//|^data:|^mailto:", ref)


def _check_syntax(path: str, content: str) -> list[str]:
    suffix = pathlib.Path(path).suffix.lower()
    problems = []

    if not content.strip():
        return ["The file is empty."]

    if suffix not in {".md", ".markdown"} and content.lstrip().startswith("```"):
        problems.append("The file starts with a markdown code fence; it must contain only code.")

    if suffix == ".py":
        try:
            ast.parse(content)
        except SyntaxError as e:
            problems.append(f"Python syntax error on line {e.lineno}: {e.msg}")

    elif suffix == ".json":
        try:
            json.loads(content)
        except json.JSONDecodeError as e:
            problems.append(f"Invalid JSON on line {e.lineno}: {e.msg}")

    elif suffix in {".js", ".mjs", ".cjs"} and shutil.which("node"):
        # Only checked when Node.js is installed. Files with import/export are skipped,
        # because older Node versions report those as errors in a plain .js file.
        if not re.search(r"^\s*(import|export)\s", content, re.MULTILINE):
            try:
                result = subprocess.run(
                    ["node", "--check", str(get_project_root() / path)],
                    capture_output=True, text=True, timeout=15,
                )
                if result.returncode != 0:
                    error = next(
                        (line for line in result.stderr.splitlines() if "Error" in line),
                        result.stderr.strip()[:300],
                    )
                    problems.append(f"JavaScript syntax error: {error}")
            except (subprocess.TimeoutExpired, OSError):
                pass

    return problems


def review_project(plan: Plan, task_plan: TaskPlan) -> dict[str, list[str]]:
    """Return {file path: [problems]} for every file that needs fixing."""
    paths = known_project_files(plan, task_plan)
    contents = {p: read_file.run(p) for p in paths}
    existing = {p for p, c in contents.items() if c}
    problems: dict[str, list[str]] = {}

    def add(path: str, message: str):
        problems.setdefault(path, []).append(message)

    # Planned files that never got written
    for f in plan.files:
        path = normalize_path(f.path)
        if path not in existing:
            add(path, "The file is missing or empty.")

    # Per-file syntax checks
    for path in existing:
        for message in _check_syntax(path, contents[path]):
            add(path, message)

    # HTML files must point at files that exist
    html_files = [p for p in existing if p.endswith((".html", ".htm"))]
    for html_path in html_files:
        base = pathlib.PurePosixPath(html_path).parent
        for ref in _HTML_LOCAL_REFS.findall(contents[html_path]):
            if not _is_local(ref):
                continue
            target = normalize_path(str(base / ref.lstrip("/")))
            if target not in existing:
                add(html_path, f"References '{ref}', but no such file exists. "
                               f"Project files: {', '.join(sorted(existing))}")

    # JavaScript must only look up element ids that the HTML defines
    if html_files:
        html_ids = set()
        for html_path in html_files:
            html_ids.update(_HTML_ID.findall(contents[html_path]))
        for js_path in [p for p in existing if p.endswith((".js", ".mjs", ".jsx", ".ts", ".tsx"))]:
            js = contents[js_path]
            # ids the script creates itself (el.id = "x" / setAttribute('id', 'x')) are fine
            created = set(re.findall(r"""\.id\s*=\s*["']([\w-]+)["']""", js))
            created |= set(re.findall(r"""setAttribute\(\s*["']id["']\s*,\s*["']([\w-]+)["']""", js))
            referenced = {i for pattern in _JS_ID_REFS for i in pattern.findall(js)}
            missing = sorted(referenced - html_ids - created)
            if missing:
                add(js_path, "Looks up element ids that no HTML file defines: "
                             + ", ".join(f"#{m}" for m in missing)
                             + f". Ids that exist: {', '.join(sorted(html_ids)) or 'none'}")

    return problems
