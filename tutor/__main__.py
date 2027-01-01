"""Command line entry point: python -m tutor "Microservice" """

import argparse
import sys

from dotenv import load_dotenv

from tutor.planner import create_plan


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tutor", description="Create a JSON learning plan for a technical topic."
    )
    parser.add_argument("topic", help='for example "Microservice"')
    args = parser.parse_args()

    load_dotenv()
    try:
        plan = create_plan(args.topic)
    except Exception as error:  # Keep stdout for JSON only, and show a short message.
        print(f"Could not create a plan: {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    print(plan.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
