"""Command line entry point: python -m tutor "Microservice" """

import argparse
import logging
import sys

import httpx2
from dotenv import load_dotenv
from langchain_core import exceptions as lc

from tutor.planner import create_plan

# LangChain maps provider failures to these classes, so the advice works for any model. Some
# network failures arrive as plain httpx2 errors instead.
ADVICE = [
    (lc.ModelAuthenticationError, "Check the API key in your .env file."),
    (lc.ModelPermissionDeniedError, "This API key is not allowed to use this model."),
    (lc.ModelNotFoundError, "This model name does not exist. Check TUTOR_MODEL or --model."),
    (lc.ModelRateLimitError, "You reached a usage limit. Wait, or try another model with --model."),
    ((lc.ModelTimeoutError, httpx2.TimeoutException), "The model was too slow. Try again, or another model with --model."),
    ((lc.ModelConnectionError, httpx2.TransportError), "Could not reach the provider. Check your internet connection."),
    (lc.ModelAPIError, "The provider has a problem. Try again, or another model with --model."),
    (lc.OutputParserException, "The model's reply did not match the schema. Try again."),
]


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tutor", description="Create a JSON learning plan for a technical topic."
    )
    parser.add_argument("topic", help='for example "Microservice"')
    parser.add_argument("--model", help="provider:model to use instead of TUTOR_MODEL")
    parser.add_argument("--debug", action="store_true", help="show all logs and the full error")
    args = parser.parse_args()

    # Logs go to stderr, so stdout holds only JSON. INFO includes each request and retry.
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    load_dotenv()
    try:
        plan = create_plan(args.topic, args.model)
    except Exception as error:
        logging.debug("Full error", exc_info=True)
        print(f"Could not create a plan: {type(error).__name__}: {error}", file=sys.stderr)
        for error_class, advice in ADVICE:
            if isinstance(error, error_class):
                print(advice, file=sys.stderr)
                break
        return 1

    print(plan.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
