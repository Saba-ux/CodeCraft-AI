import io
import re
import shutil
import time
import uuid
import zipfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from agent.graph import agent
from agent.tools import BASE_DIR, use_project_root
from preview import build_preview_html

# Each browser session gets its own folder, so users never overwrite each other (issue 13)
PROJECTS_DIR = BASE_DIR / "generated_projects"
MAX_PROJECT_AGE_SECONDS = 24 * 60 * 60  # delete other sessions' folders older than a day

LANGUAGE_MAP = {
    ".html": "html", ".css": "css", ".js": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".py": "python", ".md": "markdown",
    ".json": "json", ".yml": "yaml", ".yaml": "yaml", ".toml": "toml", ".sql": "sql",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_zip(folder: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in folder.rglob("*"):
            if file.is_file():
                zf.write(file, arcname=file.relative_to(folder))
    return buffer.getvalue()


def session_project_folder() -> Path:
    if "session_id" not in st.session_state:
        st.session_state.session_id = uuid.uuid4().hex[:12]
    return PROJECTS_DIR / st.session_state.session_id


def delete_old_projects(keep: Path) -> None:
    """Free disk space: remove project folders that haven't changed for a day."""
    if not PROJECTS_DIR.exists():
        return
    now = time.time()
    for folder in PROJECTS_DIR.iterdir():
        if folder.is_dir() and folder != keep and now - folder.stat().st_mtime > MAX_PROJECT_AGE_SECONDS:
            shutil.rmtree(folder, ignore_errors=True)



STEP_LABELS = {
    "planner": "Planning the project",
    "architect": "Designing the files and shared contract",
    "coder": "Writing code",
    "reviewer": "Reviewing the code",
    "fixer": "Fixing problems",
}


def run_agent(user_prompt: str, folder: Path, status) -> dict:
    """Run the graph step by step, showing progress, and return the final state (issue 16)."""
    final_state: dict = {"user_prompt": user_prompt}
    with use_project_root(folder):
        for update in agent.stream(
            {"user_prompt": user_prompt},
            {"recursion_limit": 100},
            stream_mode="updates",
        ):
            for node, changes in update.items():
                changes = changes or {}
                final_state.update(changes)  # no reducers in AgentState, so last write wins

                if node == "planner":
                    plan = changes["plan"]
                    status.write(f"📝 Plan ready: **{plan.name}** ({len(plan.files)} files)")
                elif node == "architect":
                    steps = changes["task_plan"].implementation_steps
                    status.write(f"🏗️ {len(steps)} steps planned")
                elif node == "coder" and "coder_state" in changes:
                    cs = changes["coder_state"]
                    done_step = cs.task_plan.implementation_steps[cs.current_step_idx - 1]
                    status.write(f"💻 Wrote `{done_step.filepath}` "
                                 f"({cs.current_step_idx}/{len(cs.task_plan.implementation_steps)})")
                elif node == "reviewer":
                    problems = changes.get("problems") or {}
                    if problems:
                        count = sum(len(v) for v in problems.values())
                        status.write(f"🔍 Review found {count} problem(s) in: "
                                     + ", ".join(f"`{p}`" for p in problems))
                    else:
                        status.write("🔍 Review passed")
                elif node == "fixer":
                    status.write(f"🔧 Fix round {changes.get('fix_round')} done")

                status.update(label=STEP_LABELS.get(node, node) + "…")
    return final_state


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.set_page_config(page_title="CodeCraft AI", page_icon="🤖", layout="wide")
st.title("🤖 CodeCraft AI")

for key, default in {"generated": False, "result": None, "selected_file": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default

project_folder = session_project_folder()

user_prompt = st.text_area(
    "Describe the software you want to build",
    height=180,
    placeholder="Example: Build a modern responsive Todo application using HTML, CSS and JavaScript.",
)

if st.button("🚀 Generate Project", type="primary"):
    if not user_prompt.strip():
        st.warning("Please enter a project description.")
        st.stop()

    # Forget the previous project first, so a failed run never shows old results (issues 14, 15)
    st.session_state.generated = False
    st.session_state.result = None
    st.session_state.selected_file = None

    delete_old_projects(keep=project_folder)
    if project_folder.exists():
        shutil.rmtree(project_folder)
    project_folder.mkdir(parents=True)

    with st.status("Starting…", expanded=True) as status:
        try:
            st.session_state.result = run_agent(user_prompt, project_folder, status)
            st.session_state.generated = True
            status.update(label="Project generated", state="complete", expanded=False)
        except Exception as e:
            status.update(label="Generation failed", state="error", expanded=True)
            st.error(f"Generation failed: {e}")

if st.session_state.generated and st.session_state.result:
    result = st.session_state.result
    plan = result["plan"]

    remaining = result.get("problems") or {}
    if remaining:
        st.warning(
            "✅ Project generated, but the reviewer still found problems after the fix rounds:\n\n"
            + "\n".join(f"- `{path}`: {p}" for path, items in remaining.items() for p in items)
        )
    else:
        st.success("✅ Project generated successfully!")

    st.download_button(
        label="⬇️ Download Project as ZIP",
        data=create_zip(project_folder),
        file_name=f"{re.sub(r'[^A-Za-z0-9_-]+', '_', plan.name).strip('_') or 'project'}.zip",
        mime="application/zip",
        use_container_width=True,
    )

    st.subheader("Project Summary")
    st.write(f"### {plan.name}")
    st.write(plan.description)
    st.write("###  Technology")
    st.info(plan.techstack)
    st.write("###  Features")
    for feature in plan.features:
        st.write(f"✅ {feature}")
    st.write("### 📁 Files")
    for file in plan.files:
        st.write(f"📄 {file.path}")

    st.divider()
    st.subheader("📂 Generated Files")

    files = sorted(f for f in project_folder.rglob("*") if f.is_file())
    col1, col2 = st.columns([1, 2])

    with col1:
        for file in files:
            relative = file.relative_to(project_folder).as_posix()
            if st.button(f"📄 {relative}", use_container_width=True, key=f"file-{relative}"):
                # Store the relative path (text), not a Path object to a file that may disappear
                st.session_state.selected_file = relative

    with col2:
        selected = st.session_state.selected_file
        selected_path = project_folder / selected if selected else None
        if selected_path and selected_path.is_file():
            content = selected_path.read_text(encoding="utf-8", errors="replace")
            st.caption(selected)
            st.code(content, language=LANGUAGE_MAP.get(selected_path.suffix.lower(), "text"))
        else:
            st.info("Select a file from the left.")

    st.divider()
    st.subheader("🌐 Live Preview")
    preview = build_preview_html(project_folder)
    if preview:
        if hasattr(st, "iframe"):  # newer Streamlit; components.html is deprecated there
            st.iframe(preview, height=700)
        else:
            components.html(preview, height=700, scrolling=True)
    else:
        st.info("Live preview is available only for HTML/CSS/JS projects with an index.html.")
