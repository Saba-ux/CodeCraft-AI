"""CodeCraft AI REST API.

Run locally:  uvicorn api.main:app --reload
Docs:         http://127.0.0.1:8000/docs
"""
import io
import uuid
import zipfile
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse

from api import db, service
from api.schemas import FileContent, GenerateRequest, RunCreated, RunDetail, RunSummary, Stats, Status


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="CodeCraft AI API",
    description="Turn a plain-English app idea into a complete multi-file project.",
    version="1.0.0",
    lifespan=lifespan,
)


def _get_run_or_404(run_id: str) -> dict:
    run = db.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return run


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/projects", response_model=RunCreated, status_code=202)
def create_project(req: GenerateRequest, background: BackgroundTasks) -> RunCreated:
    """Start generating a project. Poll GET /projects/{id} until status is done or failed."""
    run_id = uuid.uuid4().hex[:12]
    db.create_run(run_id, req.prompt.strip())
    background.add_task(service.generate, run_id, req.prompt.strip())
    return RunCreated(id=run_id, status="queued")


@app.get("/projects", response_model=list[RunSummary])
def list_projects(
    limit: int = Query(20, ge=1, le=100),
    status: Optional[Status] = None,
) -> list[dict]:
    return db.list_runs(limit=limit, status=status)


@app.get("/projects/{run_id}", response_model=RunDetail)
def get_project(run_id: str) -> dict:
    run = _get_run_or_404(run_id)
    run["files"] = service.list_run_files(run_id)
    return run


@app.get("/projects/{run_id}/files/{file_path:path}", response_model=FileContent)
def get_file(run_id: str, file_path: str) -> FileContent:
    _get_run_or_404(run_id)
    folder = service.run_folder(run_id).resolve()
    target = (folder / file_path).resolve()
    if folder not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileContent(path=file_path, content=target.read_text(encoding="utf-8", errors="replace"))


@app.get("/projects/{run_id}/download")
def download_project(run_id: str) -> StreamingResponse:
    run = _get_run_or_404(run_id)
    if run["status"] != "done":
        raise HTTPException(status_code=409, detail=f"Run is {run['status']}, not done")
    folder = service.run_folder(run_id)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in folder.rglob("*"):
            if path.is_file():
                zf.write(path, arcname=path.relative_to(folder))
    buffer.seek(0)
    name = (run["plan"] or {}).get("name", run_id).replace(" ", "_")
    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
    )


@app.get("/stats", response_model=Stats)
def get_stats() -> dict:
    return db.stats()
