#!/usr/bin/env python3
"""Hand a brief to Claude Code (`claude -p`) non-interactively.

    python run_claude.py --task <brief.md> [--mode read|write|full] [--model M] [--effort E] [--resume ID]

When it is started from inside a Claude Code session, the launcher clears the ANTHROPIC_* and
CLAUDE_CODE_* variables that session exported, so the child signs in with its own login instead of
borrowing the parent's credentials or session identity. Keep one with --keep-env NAME if you set it
on purpose (for example an API key). Started from a plain terminal, nothing is cleared.
CLAUDE_CONFIG_DIR and CLAUDE_CODE_GIT_BASH_PATH are always kept.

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
# Variables a Claude Code session sets for its children; any of them means "started from inside a session".
PARENT_MARKERS = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_ENTRYPOINT")
# User configuration, not something the parent session injected.
ALWAYS_KEEP = ("CLAUDE_CODE_GIT_BASH_PATH",)


def child_env(environ, keep):
    if not any(k in environ for k in PARENT_MARKERS):
        return dict(environ), []
    env = _runner.scrub_env(dict(environ), CLEAR_PREFIXES, _runner.PARENT_SESSION_NAMES,
                            list(keep) + list(ALWAYS_KEEP))
    return env, sorted(set(environ) - set(env))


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
    env, cleared = child_env(os.environ, args.keep_env)
    notes = ["cleared parent-session variables: " + (", ".join(cleared) if cleared else "none")]
    return _runner.Plan(argv=argv, cwd=workdir, env=env, parse=parse, notes=notes)


def add_args(p) -> None:
    p.add_argument("--effort", help="effort level, e.g. low / medium / high")


def cli(argv=None) -> int:
    return _runner.main("claude", "Run a brief through Claude Code non-interactively.", make_plan, add_args, argv)


if __name__ == "__main__":
    sys.exit(cli())
