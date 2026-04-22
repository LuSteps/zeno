# from fastapi import FastAPI

# app = FastAPI()


# @app.get("/")
# async def root():
#     return {"message": "Hello World"}

"""
main.py
-------
CLI entry point.

Usage
-----
# Run the full indexing pipeline (download + chunk + upsert):
    python main.py --index

# Ask a question:
    python main.py --query "Who is Dennis?"

# Run indexing then immediately ask a question:
    python main.py --index --query "Who is Dennis?"
"""

import argparse
import logging

from pipeline import run_indexing, run_query

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Zeno assistant")
    parser.add_argument(
        "--index",
        action="store_true",
        help="Download PDFs from Drive, chunk, embed, and upsert to Pinecone.",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="Ask a question about Dennis.",
    )
    args = parser.parse_args()

    if not args.index and not args.query:
        parser.print_help()
        return

    if args.index:
        run_indexing()

    if args.query:
        answer = run_query(args.query)
        print("\n=== Answer ===")
        print(answer)


if __name__ == "__main__":
    main()
