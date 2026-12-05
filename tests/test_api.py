import io
import zipfile

from agent import graph
from tests.conftest import FakeLLM


def generate(client, prompt="Build a colourful todo app in HTML, CSS and JS"):
    resp = client.post("/projects", json={"prompt": prompt})
    assert resp.status_code == 202
    return resp.json()["id"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_generate_project_end_to_end(client):
    run_id = generate(client)  # TestClient runs the background task before returning

    run = client.get(f"/projects/{run_id}").json()
    assert run["status"] == "done"
    assert run["plan"]["name"] == "Todo App"
    assert run["files"] == ["index.html", "script.js"]
    assert run["file_count"] == 2

    file = client.get(f"/projects/{run_id}/files/script.js").json()
    assert file["content"] == "// generated script.js"


def test_download_zip(client):
    run_id = generate(client)
    resp = client.get(f"/projects/{run_id}/download")
    assert resp.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(resp.content)).namelist()
    assert sorted(names) == ["index.html", "script.js"]


def test_runs_are_isolated(client, tmp_path):
    first, second = generate(client), generate(client)
    assert first != second
    assert (tmp_path / "runs" / first / "index.html").exists()
    assert (tmp_path / "runs" / second / "index.html").exists()


def test_list_and_filter_runs(client):
    generate(client)
    generate(client)
    assert len(client.get("/projects").json()) == 2
    assert len(client.get("/projects", params={"status": "failed"}).json()) == 0
    assert len(client.get("/projects", params={"limit": 1}).json()) == 1


def test_failure_is_recorded(client, monkeypatch):
    monkeypatch.setattr(graph, "llm", FakeLLM(fail=True))
    run_id = generate(client)
    run = client.get(f"/projects/{run_id}").json()
    assert run["status"] == "failed"
    assert "LLM unavailable" in run["error"]
    assert client.get(f"/projects/{run_id}/download").status_code == 409


def test_stats(client, monkeypatch):
    generate(client)
    monkeypatch.setattr(graph, "llm", FakeLLM(fail=True))
    generate(client)
    stats = client.get("/stats").json()
    assert stats["total_runs"] == 2
    assert stats["succeeded"] == 1
    assert stats["failed"] == 1
    assert stats["files_generated"] == 2


def test_prompt_validation(client):
    assert client.post("/projects", json={"prompt": "short"}).status_code == 422
    assert client.post("/projects", json={}).status_code == 422


def test_unknown_run_is_404(client):
    assert client.get("/projects/doesnotexist").status_code == 404


def test_path_traversal_blocked(client):
    run_id = generate(client)
    resp = client.get(f"/projects/{run_id}/files/..%2F..%2Ftest.db")
    assert resp.status_code == 404
