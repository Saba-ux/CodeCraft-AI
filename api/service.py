"""Runs the LangGraph agent for one request, in its own project folder."""
import os
import time
from pathlib import Path

from api import db
from agent.tools import project_root

RECURSION_LIMIT = 100


def runs_dir() -> Path:
    return Path(os.getenv("CODECRAFT_RUNS_DIR", "runs"))


def run_folder(run_id: str) -> Path:
    return runs_dir() / run_id


def list_run_files(run_id: str) -> list[str]:
    folder = run_folder(run_id)
    if not folder.is_dir():
        return []
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


def generate(run_id: str, prompt: str) -> None:
    """Run the Planner -> Architect -> Coder graph and record the outcome."""
    from agent.graph import agent  # imported here so the API starts even if the LLM is misconfigured

    db.mark_running(run_id)
    start = time.perf_counter()
    try:
        with project_root(run_folder(run_id)):
            result = agent.invoke({"user_prompt": prompt}, {"recursion_limit": RECURSION_LIMIT})
        plan = result["coder_state"].task_plan.plan
        db.mark_done(
            run_id,
            plan=plan.model_dump(),
            file_count=len(list_run_files(run_id)),
            duration_s=time.perf_counter() - start,
        )
    except Exception as exc:  # record every failure instead of losing it in a background thread
        db.mark_failed(run_id, error=f"{type(exc).__name__}: {exc}", duration_s=time.perf_counter() - start)
