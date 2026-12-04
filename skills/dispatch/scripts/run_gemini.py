#!/usr/bin/env python3
"""Hand a brief to the Gemini CLI (`gemini -p`) non-interactively.

    python run_gemini.py --task <brief.md> [--mode read|write|full] [--model M] [--resume ID]

Uses whatever account you signed in with in the Gemini CLI. Outputs next to the brief:
<brief>_last.md, <brief>_gemini.log (JSON result), <brief>_gemini.err.log.
See _runner.py for exit codes and the shared options.
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _runner  # noqa: E402

APPROVAL = {"read": "plan", "write": "auto_edit", "full": "yolo"}
# The brief arrives on stdin; -p only has to switch on headless mode and point at it.
HEADLESS_PROMPT = "Follow the task given above on stdin."


def make_parse(session: str):
    def parse(raw: str) -> _runner.Parsed:
        start = raw.find("{")
        if start < 0:
            raise ValueError("no JSON object in output")
        data = json.loads(raw[start:])
        if data.get("error"):
            raise ValueError(f"gemini reported an error: {data['error']}")
        return _runner.Parsed(reply=data["response"], session=data.get("session_id") or session)
    return parse


def make_plan(args, extra, task, workdir: Path, bin_path: str, last: Path) -> _runner.Plan:
    argv = [bin_path, "-p", HEADLESS_PROMPT, "--output-format", "json",
            "--approval-mode", APPROVAL[args.mode]]
    if args.resume:
        session = args.resume
        argv += ["--resume", session]
    else:
        session = str(uuid.uuid4())
        argv += ["--session-id", session]
    if args.model:
        argv += ["-m", args.model]
    for d in args.add_dir:
        argv += ["--include-directories", str(Path(d).resolve())]
    if args.trust:
        argv.append("--skip-trust")
    argv += extra
    env = _runner.scrub_env(dict(os.environ), _runner.PARENT_SESSION_PREFIXES,
                            _runner.PARENT_SESSION_NAMES, args.keep_env)
    return _runner.Plan(argv=argv, cwd=workdir, env=env, parse=make_parse(session))


def add_args(p) -> None:
    p.add_argument("--trust", action="store_true",
                   help="trust the workdir for this run (needed when the CLI refuses an untrusted folder)")


def cli(argv=None) -> int:
    return _runner.main("gemini", "Run a brief through the Gemini CLI non-interactively.", make_plan, add_args, argv)


if __name__ == "__main__":
    sys.exit(cli())
