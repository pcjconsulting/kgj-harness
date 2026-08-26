from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .workflow import BookkeeperHarness


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Reconcile JIB and run-statement PDF extraction")
    parser.add_argument("--jib", action="append", type=Path, default=[], help="JIB PDF (repeatable)")
    parser.add_argument("--run-statement", action="append", type=Path, default=[], help="Run Statement PDF (repeatable)")
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument("--text-model", help="Agents SDK model for text extraction")
    parser.add_argument("--vision-model", help="Agents SDK vision model")
    parser.add_argument("--dpi", type=int, default=200)
    return parser


async def async_main(args: argparse.Namespace) -> int:
    harness = BookkeeperHarness(args.output_dir, args.text_model, args.vision_model, args.dpi)
    jobs = [("jib", path) for path in args.jib]
    # If no JIB was supplied, execution naturally proceeds to Run Statements (Step 5).
    jobs.extend(("run", path) for path in args.run_statement)
    if not jobs:
        raise SystemExit("Supply at least one --jib or --run-statement PDF")
    review_required = False
    for document_type, path in jobs:
        result = await harness.process(document_type, path)
        print(f"{path}: {result.status} -> {result.output_path}")
        if result.discrepancies:
            review_required = True
            for item in result.discrepancies:
                print(f"  {item.path}: text={item.text_value!r}, vision={item.vision_value!r}")
    return 2 if review_required else 0


def main() -> None:
    args = build_parser().parse_args()
    raise SystemExit(asyncio.run(async_main(args)))


if __name__ == "__main__":
    main()

