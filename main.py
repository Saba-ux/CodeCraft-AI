import argparse
import sys
import traceback

from agent.graph import agent
from agent.tools import get_project_root


def main():
    parser = argparse.ArgumentParser(description="Run engineering project planner")
    parser.add_argument("--recursion-limit", "-r", type=int, default=100,
                        help="Recursion limit for processing (default: 100)")

    args = parser.parse_args()

    try:
        user_prompt = input("Enter your project prompt: ")
        result = agent.invoke(
            {"user_prompt": user_prompt},
            {"recursion_limit": args.recursion_limit}
        )
        plan = result["plan"]
        print(f"\nGenerated '{plan.name}' in {get_project_root()}")
        for f in plan.files:
            print(f"  - {f.path}")
        problems = result.get("problems") or {}
        if problems:
            print("\nThe reviewer still found problems:")
            for path, items in problems.items():
                for item in items:
                    print(f"  - {path}: {item}")
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(0)
    except Exception as e:
        traceback.print_exc()
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()