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
- **Coder Agent** – Implements each task, writes directly into files, and uses available tools like a real developer.

<div style="text-align: center;">
    <img src="resources/img.png" alt="Coder Agent Architecture" width="90%"/>
</div>


## 🚀 Getting Started

### Prerequisites

- Make sure you have `uv` installed, follow the instructions [here](https://github.com/astral-sh/uv) to install it.
- Ensure that you have created a Groq account and have your API key ready. Create an API key [here](https://console.groq.com/keys).

### ⚙️ Installation and Startup

- Create a virtual environment using: `uv venv` and activate it using `source .venv/bin/activate`
- Install the dependencies using: `uv pip install -r pyproject.toml`
- Create a `.env` file in the project root and add your Groq API key:
  ```
  GROQ_API_KEY=your_groq_api_key_here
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

## ⚠️ Notes

- Live preview currently supports HTML/CSS/JS projects (looks for `index.html`, `style.css`, and `script.js` in the generated output).
- Generation can take a little while depending on prompt complexity and the configured recursion limit.

##  Contributing

Issues and pull requests are welcome. If you run into a bug or have an idea for an improvement, feel free to open an issue.

##  License

No license has been specified for this project yet.


## REST API (FastAPI)

CodeCraft AI also runs as a REST API. Each request generates into its own folder, and every run is stored in a SQLite database.

```bash
uv sync
uv run uvicorn api.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

| Method | Endpoint | What it does |
|---|---|---|
| POST | `/projects` | Start a generation run (`{"prompt": "..."}`); returns its id |
| GET | `/projects` | List runs, newest first (`?status=done&limit=20`) |
| GET | `/projects/{id}` | Status, plan, files and error for one run |
| GET | `/projects/{id}/files/{path}` | Content of one generated file |
| GET | `/projects/{id}/download` | Generated project as a ZIP |
| GET | `/stats` | Total runs, success and failure counts, average duration |
| GET | `/health` | Health check |

### Tests

The tests replace the LLM with a fake one, so they run the full LangGraph pipeline without a Groq key.

```bash
uv run pytest
```


## Run with Docker

One image runs both the API and the Streamlit app. Put your `GROQ_API_KEY` in `.env` first.

```bash
docker compose up --build
```

- API and docs: http://localhost:8000/docs
- Streamlit app: http://localhost:8501

Run history (SQLite) and generated projects are kept in Docker volumes, so they survive restarts. Stop with `docker compose down`.

GitHub Actions runs the tests and builds the Docker image on every push and pull request.
