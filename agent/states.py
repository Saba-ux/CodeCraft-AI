from typing import Optional, TypedDict

from pydantic import BaseModel, Field


class File(BaseModel):
    path: str = Field(description="The path to the file to be created or modified")
    purpose: str = Field(
        description="The purpose of the file, e.g. 'main application logic', 'data processing module', etc.")


class Plan(BaseModel):
    name: str = Field(description="Project name")

    description: str = Field(
        description="Short project description"
    )

    techstack: str = Field(
        description="Technology stack used"
    )

    features: list[str] = Field(
        description="List of requested features"
    )

    files: list[File] = Field(
        description="Files required for the project"
    )


class ImplementationTask(BaseModel):
    filepath: str = Field(description="The path to the file to be modified")
    task_description: str = Field(
        description="A detailed description of the task to be performed on the file, e.g. 'add user authentication', 'implement data processing logic', etc.")


class TaskPlan(BaseModel):
    shared_contract: str = Field(
        description=(
            "The exact names every file must agree on, decided BEFORE any code is written: "
            "HTML element ids and CSS classes, JavaScript function names, module/file names and "
            "what each exports, API routes with request/response fields, database table and "
            "column names, and localStorage keys. Use exact strings, one item per line."
        )
    )
    implementation_steps: list[ImplementationTask] = Field(
        description="A list of steps to be taken to implement the task")


class CoderState(BaseModel):
    task_plan: TaskPlan = Field(description="The plan for the task to be implemented")
    current_step_idx: int = Field(0, description="The index of the current step in the implementation steps")


class AgentState(TypedDict, total=False):
    """Everything that flows through the graph. Each node returns only the keys it changes."""
    user_prompt: str
    plan: Plan
    task_plan: TaskPlan
    coder_state: CoderState
    status: str                     # "DONE" once every implementation step is written
    problems: dict[str, list[str]]  # file path -> problems found by the reviewer
    fix_round: int                  # how many review-and-fix rounds have run
