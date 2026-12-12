"""Command line: check a model folder, a template file or a Hub model."""

import argparse
import json
import sys
from pathlib import Path

from . import CHECKS, Broken, __version__, from_path, run
from .hub import from_hub


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="chat-template-check", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("model", help="model folder, .jinja file, or Hub id such as Qwen/Qwen3-0.6B")
    parser.add_argument("--revision", default="main", help="Hub branch, tag, commit or refs/pr/N")
    parser.add_argument("--check", action="append", choices=list(CHECKS), help="run only this check (repeatable)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        local = Path(args.model).exists()
        template = from_path(args.model) if local else from_hub(args.model, args.revision)
    except (OSError, ValueError, Broken) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    results = run(template, args.check)
    if args.json:
        rows = [{"check": r.check, "status": r.status, "message": r.message} for r in results]
        print(json.dumps({"schema_version": 1, "model": args.model, "results": rows}, indent=2))
    else:
        for result in results:
            print(result)
    bad = {"FAIL", "WARN"} if args.strict else {"FAIL"}
    return 1 if any(result.status in bad for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
