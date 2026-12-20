import contextvars
import pathlib
from contextlib import contextmanager

from langchain_core.tools import tool

# The app's own folder (the one holding app.py), whatever folder you start it from
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PROJECT_ROOT = BASE_DIR / "generated_project"

# Which folder the current run writes into. A context variable keeps it separate for each
# user: every Streamlit session runs in its own thread, and each thread sees its own value.
_project_root: contextvars.ContextVar[pathlib.Path] = contextvars.ContextVar(
    "project_root", default=DEFAULT_PROJECT_ROOT
)


def get_project_root() -> pathlib.Path:
    return _project_root.get()


@contextmanager
def use_project_root(path):
    """Inside this block, every tool reads and writes in `path` instead of the default folder."""
    token = _project_root.set(pathlib.Path(path).resolve())
    try:
        yield
    finally:
        _project_root.reset(token)


def safe_path_for_project(path: str) -> pathlib.Path:
    root = get_project_root().resolve()
    p = (root / path).resolve()
    if p != root and not p.is_relative_to(root):
        raise ValueError("Attempt to write outside project root")
    return p


@tool
def write_file(path: str, content: str) -> str:
    """Writes content to a file at the specified path within the project root."""
    p = safe_path_for_project(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    return f"WROTE:{p}"


@tool
def read_file(path: str) -> str:
    """Reads content from a file at the specified path within the project root."""
    p = safe_path_for_project(path)
    if not p.exists():
        return ""
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


@tool
def list_files(directory: str = ".") -> str:
    """Lists all files in the specified directory within the project root."""
    p = safe_path_for_project(directory)
    if not p.is_dir():
        return f"ERROR: {p} is not a directory"
    root = get_project_root().resolve()
    files = [f.relative_to(root).as_posix() for f in p.glob("**/*") if f.is_file()]
    return "\n".join(files) if files else "No files found."
