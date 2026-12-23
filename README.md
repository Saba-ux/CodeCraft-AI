# 🤖 CodeCraft AI

**CodeCraft AI** is an AI-powered multi-agent software engineering assistant that generates complete, working web applications from natural language prompts. Describe what you want to build, and a graph of specialized AI agents plans the project, writes the code, and hands you a ready-to-download project — with a live in-browser preview.


### 🔗 Links

- **Live Demo:** [codecraft-ai-lg.streamlit.app](https://codecraft-ai-lg.streamlit.app)
- **GitHub Repo:** [github.com/Saba-ux/CodeCraft-AI](https://github.com/Saba-ux/CodeCraft-AI)

##  Features

- **Natural language to code** — describe an app in plain English and get a full project scaffold
- **Multi-agent pipeline** — built with [LangGraph](https://github.com/langchain-ai/langgraph), orchestrating planning and coding agents rather than a single monolithic prompt
- **Live preview** — HTML/CSS/JS projects render directly in the browser as soon as they're generated
- **File explorer** — browse every generated file and view its syntax-highlighted contents
- **One-click export** — download the entire generated project as a `.zip`
- **Two interfaces** — a Streamlit web UI (`app.py`) and a command-line runner (`main.py`)

#  Architecture

- **Planner Agent** – Analyzes your request and generates a detailed project plan.
- **Architect Agent** – Breaks down the plan into specific engineering tasks with explicit context for each file.
- **Coder Agent** – Writes one file per step. Each call gets the plan, a shared contract of names (ids, functions, routes), a map of all project files, and the code already written.
- **Reviewer** – Checks the project without an LLM: syntax errors, missing files, broken `<link>`/`<script>` paths, and JavaScript looking up element ids the HTML doesn't define.
- **Fixer Agent** – Rewrites only the files the reviewer flagged, with the list of problems, then the reviewer checks again (up to `MAX_FIX_ROUNDS` times).



## 🚀 Getting Started

### Prerequisites

- Make sure you have `uv` installed, follow the instructions [here](https://github.com/astral-sh/uv) to install it.
- Ensure that you have created a Groq account and have your API key ready. Create an API key [here](https://console.groq.com/keys).

### ⚙️ Installation and Startup

- Install the dependencies (this also creates `.venv`): `uv sync`, then activate it with `source .venv/bin/activate`
- Create a `.env` file in the project root and add your Groq API key:
  ```
  GROQ_API_KEY=your_groq_api_key_here
  # optional
  GROQ_MODEL=openai/gpt-oss-120b
  MAX_FIX_ROUNDS=2
  LOG_LEVEL=INFO
  ```

Now that we are done with all the set-up & installation steps we can start the application using the following command:

```bash
streamlit run app.py
```

Or, to run it from the command line instead:

```bash
python main.py
```

###  Example Prompts

- Build a modern responsive Todo application using HTML, CSS and JavaScript.
- Create a simple calculator web application.
- Create a simple blog API in FastAPI with a SQLite database.

## 📸 Example Output

Prompt: *"Build a Calculator."* The complete generated project is in [`examples/calculator/`](examples/calculator/), exactly as CodeCraft AI produced it.

## 🗂️ Project Structure

```
app.py               Streamlit web UI (progress, file explorer, live preview, ZIP download)
main.py              Command-line runner
agent/
  graph.py           LangGraph pipeline: planner → architect → coder → reviewer ⇄ fixer
  prompts.py         Prompts for every agent
  states.py          Pydantic models and the graph state
  context.py         Builds what the coder sees: plan, shared contract, file map, sibling code
  validation.py      Non-LLM checks: cleans model output, aligns file names, reviews the project
  tools.py           Safe file read/write inside the current project folder
tests/               pytest tests (no API key or network needed)
```

## 🧪 Running Tests

The tests replace the LLM with a fake one, so they run offline and cost nothing:

```bash
uv pip install pytest
pytest
```

## ⚠️ Notes

- **Live preview** works for HTML/CSS/JS projects with an `index.html`. Every local stylesheet and script it links to is inlined, whatever its name or folder; CDN links are left as they are.
- **Where files go:** the web UI gives each browser session its own folder under `generated_projects/` (old folders are deleted after 24 hours). `python main.py` writes to `generated_project/`.
- **What the reviewer checks:** syntax (Python, JSON, and JavaScript when Node.js is installed), missing files, broken `<link>`/`<script>` paths, and JavaScript looking up element ids that the HTML doesn't define. It does not check visual layout or run the app.
- **Your API key** belongs in `.env`, which is git-ignored. Never commit it or share it in a ZIP.
- Generation takes longer when the reviewer finds problems, because each flagged file is rewritten (up to `MAX_FIX_ROUNDS` rounds).

##  Contributing

Issues and pull requests are welcome. If you run into a bug or have an idea for an improvement, feel free to open an issue.

##  License

No license has been specified for this project yet.
