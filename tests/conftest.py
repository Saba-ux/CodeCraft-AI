"""Shared test setup. No test calls Groq: the LLM is replaced by fakes."""
import os

# ChatGroq is created when agent.graph is imported; it only needs a key to exist.
os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")
os.environ.setdefault("LOG_LEVEL", "WARNING")

import pytest  # noqa: E402

from agent.states import File, ImplementationTask, Plan, TaskPlan  # noqa: E402
from agent.tools import use_project_root  # noqa: E402


@pytest.fixture
def project_dir(tmp_path):
    """Run the test with every tool reading and writing in a fresh temporary folder."""
    with use_project_root(tmp_path):
        yield tmp_path


def make_plan(files, name="Test App"):
    return Plan(
        name=name, description="A test project", techstack="HTML/CSS/JS",
        features=["one feature"], files=[File(path=f, purpose=f"purpose of {f}") for f in files],
    )


def make_task_plan(files, contract=""):
    return TaskPlan(
        shared_contract=contract,
        implementation_steps=[ImplementationTask(filepath=f, task_description=f"write {f}") for f in files],
    )
