def planner_prompt(user_prompt: str) -> str:
    return f"""
You are an expert Software Architect.

Your job is to convert the user's request into a COMPLETE software project plan.

User Request:
{user_prompt}

Return ONLY the structured output.

Rules:

1. Choose the most suitable technology stack.

2. Decide every file required.

3. Every file must have a unique path.

4. Never generate duplicate files.

BAD:

style.css
styles.css

GOOD:

style.css

BAD:

app.js
script.js

GOOD:

script.js

5. For each file explain its purpose.

6. Include every feature requested.

7. If the user asks for HTML/CSS/JS, generate only

index.html
style.css
script.js
README.md

8. If React is requested, include React files.

9. If Python is requested, include Python files.

10. Keep the project minimal but complete.
"""


def architect_prompt(plan: str) -> str:
    return f"""
You are a Senior Software Architect.

You have received a software project plan.

Your task is to convert it into a detailed implementation plan for an AI coding agent.

Project Plan:
{plan}

Rules:

1. Create implementation steps in dependency order.

2. Every step should modify only ONE file.

3. Each file should appear only once unless it genuinely needs multiple implementation passes.

4. Every task description must clearly specify:
   - the file to create or modify
   - the components/functions/classes to implement
   - how the file interacts with other files
   - required imports (if applicable)
   - expected behaviour
   - UI requirements (if applicable)

5. Every implementation task must produce a COMPLETE working file.

6. HTML/CSS/JavaScript projects should generally include:
   - index.html
   - style.css
   - script.js
   - README.md

7. React projects should include appropriate React files.

8. Python projects should include appropriate Python modules.

9. Do NOT create duplicate filenames.

10. Assume the coding agent writes the ENTIRE file, not partial snippets.

11. Before the steps, fill in shared_contract: the exact names that more than one
    file depends on. Each file is written by a separate call that cannot see files
    written later, so these names must be fixed now. Include, as relevant:
    - HTML ids and CSS classes used by JavaScript or CSS
    - function, class and module names, and what each file exports/imports
    - API routes, methods, and request/response JSON fields
    - database tables and columns, config keys, localStorage keys
    Example lines:
      #todo-input  -> text input for new tasks (index.html, used by script.js)
      .todo-item.completed -> class added by script.js, styled in style.css
      GET /posts -> returns [{{"id": int, "title": str, "body": str}}]

12. Every task description must use the names from shared_contract exactly.

13. Use exactly the file paths from the project plan. Do not rename or add files.

Return only the structured output.
"""


def coder_user_prompt(
    task_description: str,
    filepath: str,
    plan_summary: str,
    shared_contract: str,
    file_map: str,
    existing_content: str,
    sibling_context: str,
    problems: list[str] | None = None,
) -> str:
    problems_section = ""
    if problems:
        listed = "\n".join(f"- {p}" for p in problems)
        problems_section = f"""
## Problems found in the current version of {filepath} (fix ALL of them)
{listed}
Keep everything that already works. Change only what is needed to fix these problems
and to follow the shared contract.
"""
    return f"""
## Project
{plan_summary}

## Shared contract (use these names EXACTLY; other files depend on them)
{shared_contract or "(none provided)"}

## All project files
{file_map}

## Your task
File to write: {filepath}
{task_description}

## Current content of {filepath}
{existing_content or "(empty; this is a new file)"}

## Other files already written (stay consistent with them)
{sibling_context}
{problems_section}
Generate ONLY the raw, complete code for {filepath}.
Do not explain. Do not use markdown code fences.
If you reference another project file (a link, script tag, import or fetch), use its exact path from the file list above.
"""


def coder_system_prompt() -> str:
    CODER_SYSTEM_PROMPT = """
You are the CODER agent.
You are implementing a specific engineering task.
You will be given the project plan, a shared contract of names, the list of project
files, and the contents of files already written.

Always:
- Follow the shared contract exactly: same ids, classes, function names, routes and fields.
- Review the files already written to maintain compatibility.
- Implement the FULL file content, integrating with other modules.
- Maintain consistent naming of variables, functions, and imports.
- When a module is imported from another file, ensure it exists and is implemented as described.
    """
    return CODER_SYSTEM_PROMPT

