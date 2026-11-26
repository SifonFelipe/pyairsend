import argparse
import logging
import sys

from pyairsend.app.app import run_app


def parse_args():
    parser = argparse.ArgumentParser(description="Run the PyAirSend application.")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Run the application in debug mode.",
    )
    return parser.parse_args()


def setup_logging(debug=False):
    level = logging.DEBUG if debug else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
        force=True,
    )

    # avoids asyncio debug logs from cluttering the output
    logging.getLogger("asyncio").setLevel(logging.WARNING)


if __name__ == "__main__":
    args = parse_args()
    setup_logging(debug=args.debug)

    run_app()
