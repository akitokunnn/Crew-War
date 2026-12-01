#!/usr/bin/env python3
"""Hand a brief to Claude Code (`claude -p`) non-interactively.

    python run_claude.py --task <brief.md> --mode read|write|full [--model M] [--effort E] [--resume ID]

Before starting, the launcher clears ANTHROPIC_* and CLAUDE_CODE_* variables inherited from a
parent session, so the child signs in with its own login instead of borrowing the parent's
credentials or session identity. Keep one with --keep-env NAME if you set it on purpose.
CLAUDE_CONFIG_DIR is kept, so you can point the child at an isolated config folder.

Outputs next to the brief: <brief>_last.md, <brief>_claude.log (JSON result), <brief>_claude.err.log.
See _runner.py for exit codes and the shared options.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _runner  # noqa: E402

PERMISSION = {
    "read": ["--permission-mode", "dontAsk", "--disallowedTools", "Edit,Write,NotebookEdit"],
    "write": ["--permission-mode", "acceptEdits"],
    "full": ["--dangerously-skip-permissions"],
}
CLEAR_PREFIXES = ("ANTHROPIC_",) + _runner.PARENT_SESSION_PREFIXES


def parse(raw: str) -> _runner.Parsed:
    start = raw.find("{")
    if start < 0:
        raise ValueError("no JSON object in output")
    data = json.loads(raw[start:])
    if data.get("is_error"):
        raise ValueError(f"claude reported an error: {data.get('result') or data.get('subtype')}")
    return _runner.Parsed(reply=data["result"], session=data.get("session_id"))


def make_plan(args, extra, task, workdir: Path, bin_path: str, last: Path) -> _runner.Plan:
    argv = [bin_path, "-p", "--output-format", "json"] + PERMISSION[args.mode]
    if args.resume:
        argv += ["--resume", args.resume]
    if args.model:
        argv += ["--model", args.model]
    if args.effort:
        argv += ["--effort", args.effort]
    for d in args.add_dir:
        argv += ["--add-dir", str(Path(d).resolve())]
    argv += extra
    env = _runner.scrub_env(dict(os.environ), CLEAR_PREFIXES, _runner.PARENT_SESSION_NAMES, args.keep_env)
    return _runner.Plan(argv=argv, cwd=workdir, env=env, parse=parse)


def add_args(p) -> None:
    p.add_argument("--effort", help="effort level, e.g. low / medium / high")


def cli(argv=None) -> int:
    return _runner.main("claude", "Run a brief through Claude Code non-interactively.", make_plan, add_args, argv)


if __name__ == "__main__":
    sys.exit(cli())
