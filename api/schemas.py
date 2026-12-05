"""Request and response models for the API."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Status = Literal["queued", "running", "done", "failed"]


class GenerateRequest(BaseModel):
    prompt: str = Field(
        min_length=10,
        max_length=2000,
        description="Plain-English description of the app to build",
        examples=["Build a colourful modern todo app in HTML, CSS and JS"],
    )


class RunCreated(BaseModel):
    id: str
    status: Status


class RunSummary(BaseModel):
    id: str
    prompt: str
    status: Status
    file_count: Optional[int] = None
    duration_s: Optional[float] = None
    created_at: str
    finished_at: Optional[str] = None


class RunDetail(RunSummary):
    plan: Optional[dict] = None
    error: Optional[str] = None
    files: list[str] = []


class FileContent(BaseModel):
    path: str
    content: str


class Stats(BaseModel):
    total_runs: int
    succeeded: int
    failed: int
    avg_duration_s: float
    files_generated: int
