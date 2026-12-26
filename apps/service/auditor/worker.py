import argparse
import logging
import random
import time

from .config import load_runtime


def sweep(evidence, sources):
    # Visit every configured stream once so a busy producer cannot starve another.
    processed = 0
    for source in sources.bindings:
        processed += evidence.process_next(source)
    return processed


def main():
    import psycopg

    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Process at most one receipt per source")
    args = parser.parse_args()
    evidence, sources = load_runtime()
    delay = 1
    while True:
        try:
            count = sweep(evidence, sources)
            delay = 1
        except psycopg.OperationalError:
            if args.once:
                raise
            logging.warning("Database unavailable. Uncommitted jobs will be retried.")
            time.sleep(random.uniform(0.5, 1) * delay)
            delay = min(30, delay * 2)
            continue
        if args.once:
            return
        if count == 0:
            time.sleep(0.5)


if __name__ == "__main__":
    main()
