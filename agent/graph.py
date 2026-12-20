import logging
import os

from dotenv import load_dotenv
from langchain_groq.chat_models import ChatGroq
from langgraph.graph import END, StateGraph

from agent.context import (
    build_file_map,
    build_plan_summary,
    build_sibling_context,
    normalize_path,
)
from agent.prompts import (
    architect_prompt,
    coder_system_prompt,
    coder_user_prompt,
    planner_prompt,
)
from agent.states import AgentState, CoderState, Plan, TaskPlan
from agent.tools import read_file, write_file
from agent.validation import (
    align_steps_with_plan,
    clean_code_output,
    response_text,
    review_project,
)

_ = load_dotenv()

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# Settings can be changed in .env without touching the code
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
MAX_FIX_ROUNDS = int(os.getenv("MAX_FIX_ROUNDS", "2"))

llm = ChatGroq(
    model=MODEL_NAME,
    temperature=0.2,   # low randomness: more consistent names across files
    max_retries=3,     # retry on network errors and rate limits
    timeout=120,
)


# ---------------------------------------------------------------------------
# Two small helpers so every LLM call goes through one place
# ---------------------------------------------------------------------------

def ask_structured(schema, prompt: str, attempts: int = 3):
    """Ask for structured output; retry if the model returns nothing or invalid data."""
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            result = llm.with_structured_output(schema).invoke(prompt)
            if result is not None:
                return result
            last_error = ValueError("empty response")
        except Exception as e:  # invalid JSON, schema mismatch, API error
            last_error = e
        logger.warning("%s attempt %d/%d failed: %s", schema.__name__, attempt, attempts, last_error)
    raise ValueError(f"Could not get a valid {schema.__name__} after {attempts} attempts: {last_error}")


def ask_code(system_prompt: str, user_prompt: str, filepath: str) -> str:
    response = llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ])
    return clean_code_output(response_text(response), filepath)


def write_one_file(state: AgentState, filepath: str, task_description: str,
                   problems: list[str] | None = None) -> None:
    """Build the full context for one file, ask the model for it, and save it."""
    plan, task_plan = state["plan"], state["task_plan"]
    user_prompt = coder_user_prompt(
        task_description=task_description,
        filepath=filepath,
        plan_summary=build_plan_summary(plan),
        shared_contract=task_plan.shared_contract,
        file_map=build_file_map(plan, task_plan, filepath),
        existing_content=read_file.run(filepath),
        sibling_context=build_sibling_context(plan, task_plan, filepath, task_description),
        problems=problems,
    )
    content = ask_code(coder_system_prompt(), user_prompt, filepath)
    write_file.invoke({"path": filepath, "content": content})


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------

def planner_agent(state: AgentState) -> dict:
    """Converts the user prompt into a structured Plan."""
    plan = ask_structured(Plan, planner_prompt(state["user_prompt"]))
    logger.info("Plan: %s with %d files", plan.name, len(plan.files))
    return {"plan": plan}


def architect_agent(state: AgentState) -> dict:
    """Creates a TaskPlan from the Plan, then fixes any file names that drifted."""
    plan = state["plan"]
    task_plan = ask_structured(TaskPlan, architect_prompt(plan=plan.model_dump_json()))
    task_plan = align_steps_with_plan(plan, task_plan)
    logger.info("Architect: %d steps", len(task_plan.implementation_steps))
    logger.debug("Task plan: %s", task_plan.model_dump_json(indent=2))
    return {"task_plan": task_plan, "plan": plan}


def coder_agent(state: AgentState) -> dict:
    """Writes one implementation step per call."""
    coder_state = state.get("coder_state") or CoderState(task_plan=state["task_plan"])
    steps = coder_state.task_plan.implementation_steps

    if coder_state.current_step_idx >= len(steps):
        return {"status": "DONE"}

    task = steps[coder_state.current_step_idx]
    filepath = normalize_path(task.filepath)
    logger.info("Coder: step %d/%d -> %s", coder_state.current_step_idx + 1, len(steps), filepath)
    write_one_file(state, filepath, task.task_description)

    next_state = coder_state.model_copy(update={"current_step_idx": coder_state.current_step_idx + 1})
    return {"coder_state": next_state}


def reviewer_agent(state: AgentState) -> dict:
    """Checks the project without an LLM: syntax, missing files, broken links, unknown ids."""
    problems = review_project(state["plan"], state["task_plan"])
    if problems:
        for path, items in problems.items():
            for item in items:
                logger.warning("Review: %s: %s", path, item)
    else:
        logger.info("Review: no problems found")
    return {"problems": problems}


def fixer_agent(state: AgentState) -> dict:
    """Rewrites only the files the reviewer flagged, telling the model what is wrong."""
    tasks = {normalize_path(t.filepath): t.task_description
             for t in state["task_plan"].implementation_steps}
    for path, items in state.get("problems", {}).items():
        logger.info("Fixer: rewriting %s (%d problems)", path, len(items))
        write_one_file(state, path, tasks.get(path, f"Write the complete {path}."), problems=items)
    return {"fix_round": state.get("fix_round", 0) + 1}


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------

def after_coder(state: AgentState) -> str:
    return "reviewer" if state.get("status") == "DONE" else "coder"


def after_reviewer(state: AgentState) -> str:
    if not state.get("problems"):
        return "end"
    if state.get("fix_round", 0) >= MAX_FIX_ROUNDS:
        logger.warning("Stopping after %d fix rounds; some problems remain", MAX_FIX_ROUNDS)
        return "end"
    return "fixer"


graph = StateGraph(AgentState)

graph.add_node("planner", planner_agent)
graph.add_node("architect", architect_agent)
graph.add_node("coder", coder_agent)
graph.add_node("reviewer", reviewer_agent)
graph.add_node("fixer", fixer_agent)

graph.set_entry_point("planner")
graph.add_edge("planner", "architect")
graph.add_edge("architect", "coder")
graph.add_conditional_edges("coder", after_coder, {"coder": "coder", "reviewer": "reviewer"})
graph.add_conditional_edges("reviewer", after_reviewer, {"fixer": "fixer", "end": END})
graph.add_edge("fixer", "reviewer")

agent = graph.compile()

if __name__ == "__main__":
    result = agent.invoke({"user_prompt": "Build a colourful modern todo app in html css and js"},
                          {"recursion_limit": 100})
    print("Final State:", result)
