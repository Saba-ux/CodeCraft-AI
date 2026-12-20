import threading

import pytest

from agent.tools import get_project_root, list_files, read_file, use_project_root, write_file


def test_write_then_read(project_dir):
    write_file.invoke({"path": "css/style.css", "content": "body{}"})
    assert read_file.run("css/style.css") == "body{}"
    assert (project_dir / "css" / "style.css").exists()


def test_missing_file_reads_as_empty(project_dir):
    assert read_file.run("nope.js") == ""


def test_list_files_uses_forward_slashes(project_dir):
    write_file.invoke({"path": "a/b.py", "content": "x = 1"})
    assert list_files.run(".") == "a/b.py"


@pytest.mark.parametrize("bad_path", ["../escape.txt", "../../etc/passwd", "/etc/passwd"])
def test_cannot_write_outside_project(project_dir, bad_path):
    with pytest.raises(ValueError):
        write_file.invoke({"path": bad_path, "content": "x"})


def test_project_root_is_separate_per_thread(tmp_path):
    """Two Streamlit users run in two threads; each must see only its own folder."""
    seen = {}

    def run(name):
        with use_project_root(tmp_path / name):
            write_file.invoke({"path": "who.txt", "content": name})
            seen[name] = get_project_root().name

    threads = [threading.Thread(target=run, args=(n,)) for n in ("user1", "user2")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert seen == {"user1": "user1", "user2": "user2"}
    assert (tmp_path / "user1" / "who.txt").read_text() == "user1"
    assert (tmp_path / "user2" / "who.txt").read_text() == "user2"
