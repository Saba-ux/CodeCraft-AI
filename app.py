import re
import shutil
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from agent.graph import agent
import io
import zipfile

def create_zip(folder: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in folder.rglob("*"):
            if file.is_file():
                zf.write(file, arcname=file.relative_to(folder))
    buffer.seek(0)
    return buffer.getvalue()

st.set_page_config(
    page_title="CodeCraft AI",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 CodeCraft AI")
if "generated" not in st.session_state:
    st.session_state.generated = False

if "result" not in st.session_state:
    st.session_state.result = None

if "selected_file" not in st.session_state:
    st.session_state.selected_file = None
user_prompt = st.text_area(
    "Describe the software you want to build",
    height=180,
    placeholder="Example: Build a modern responsive Todo application using HTML, CSS and JavaScript."
)

generate = st.button("🚀 Generate Project", type="primary")
if generate:

    if not user_prompt.strip():
        st.warning("Please enter a project description.")
        st.stop()

    try:
        with st.spinner("Generating project..."):
            project_folder = Path("generated_project")

            if project_folder.exists():
                shutil.rmtree(project_folder)

            project_folder.mkdir(exist_ok=True)

            st.session_state.result = agent.invoke(
                {"user_prompt": user_prompt},
                {"recursion_limit": 100}
            )

        st.session_state.generated = True

    except Exception as e:
        st.error(str(e))

if st.session_state.generated:

    plan = st.session_state.result["coder_state"].task_plan.plan
    project_folder = Path("generated_project")
    st.success("✅ Project generated successfully!")
    zip_bytes = create_zip(project_folder)

    st.download_button(
        label="⬇️ Download Project as ZIP",
        data=zip_bytes,
        file_name=f"{plan.name.replace(' ', '_')}.zip",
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

    project_folder = Path("generated_project")

    files = sorted(
        [f for f in project_folder.rglob("*") if f.is_file()]
    )

    col1, col2 = st.columns([1, 2])

    with col1:

        st.write("### 📁 Files")

        for file in files:

            relative = file.relative_to(project_folder)

            if st.button(f"📄 {relative}", use_container_width=True):

                st.session_state.selected_file = file

    with col2:

        st.write("### 📄 File Content")

        if st.session_state.selected_file:

            file = st.session_state.selected_file

            content = file.read_text(encoding="utf-8")

            extension = file.suffix.lower()

            language_map = {
                ".html": "html",
                ".css": "css",
                ".js": "javascript",
                ".py": "python",
                ".md": "markdown",
                ".json": "json",
                ".yml": "yaml",
                ".yaml": "yaml",
            }

            st.code(
                content,
                language=language_map.get(extension, "text")
            )

        else:

            st.info("Select a file from the left.")
    st.divider()

    st.subheader("🌐 Live Preview")
    index_file = project_folder / "index.html"
    css_file = project_folder / "style.css"
    js_file = project_folder / "script.js"
    if index_file.exists():
        html = index_file.read_text(encoding="utf-8")

        css = ""

        js = ""

        if css_file.exists():
            css = css_file.read_text(encoding="utf-8")

        if js_file.exists():
            js = js_file.read_text(encoding="utf-8")
        final_html = html

        # Inline CSS (regex, robust to attribute order/spacing)
        final_html = re.sub(
            r'<link[^>]*href=["\']style\.css["\'][^>]*>',
            f"<style>{css}</style>",
            final_html
        )

        # Inline JS (regex, robust to attribute order like src before/after defer)
        final_html = re.sub(
            r'<script[^>]*src=["\']script\.js["\'][^>]*>\s*</script>',
            f"<script>{js}</script>",
            final_html
        )

        components.html(
            final_html,
            height=700,
            scrolling=True
        )
    else:
        st.info("Live preview is available only for HTML/CSS/JS projects.")