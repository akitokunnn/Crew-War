#!/usr/bin/env python3
"""Hand a brief to Codex (`codex exec`) non-interactively.

    python run_codex.py --task <brief.md> [--mode read|write|full] [--model M] [--effort E] [--resume ID]

Outputs next to the brief: <brief>_last.md, <brief>_codex.log (JSON events), <brief>_codex.err.log.
See _runner.py for exit codes and the shared options.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _runner  # noqa: E402

SANDBOX = {"read": "read-only", "write": "workspace-write", "full": "danger-full-access"}
DESKTOP_PLUGINS = (
    "computer-use@openai-bundled",
    "unified-computer-use@openai-bundled",
    "browser@openai-bundled",
    "chrome@openai-bundled",
)


def parse_events(raw: str) -> _runner.Parsed:
    session = None
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        event = json.loads(line)
        if event.get("type") == "thread.started":
            session = event["thread_id"]
            break
    return _runner.Parsed(reply=None, session=session)


def make_plan(args, extra, task, workdir: Path, bin_path: str, last: Path) -> _runner.Plan:
    argv = [bin_path, "exec"]
    if args.resume:
        argv += ["resume", args.resume]
    else:
        argv += ["--cd", str(workdir)]
        # Saved sessions show up in Codex desktop apps; keep one only when a resume is planned.
        if not args.keep_session:
            argv.append("--ephemeral")
    argv += ["--json", "--skip-git-repo-check", "-o", str(last),
             "-c", f'sandbox_mode="{SANDBOX[args.mode]}"']
    # Background executors must not operate the user's desktop or browser.
    if not args.allow_computer_use:
        for plugin in DESKTOP_PLUGINS:
            argv += ["-c", f"plugins.{plugin}.enabled=false"]
        argv += ["-c", "mcp_servers.node_repl.enabled=false"]
    if not args.resume:
        for d in args.add_dir:
            argv += ["--add-dir", str(Path(d).resolve())]
    if args.model:
        argv += ["-m", args.model]
    if args.effort:
        argv += ["-c", f"model_reasoning_effort={args.effort}"]
    # Use the priority (fast) tier only when asked; otherwise pin the normal tier so a config default
    # cannot quietly make every background run the expensive one.
    argv += ["-c", 'service_tier="priority"' if args.fast else 'service_tier="default"']
    if args.search:
        argv += ["-c", "web_search=live"]
    argv += extra
    argv.append("-")  # read the brief from stdin
    env = _runner.scrub_env(dict(os.environ), _runner.PARENT_SESSION_PREFIXES,
                            _runner.PARENT_SESSION_NAMES, args.keep_env)
    notes = []
    if args.resume and args.add_dir:
        notes.append("--add-dir is ignored when resuming; the session keeps its original directories")
    return _runner.Plan(argv=argv, cwd=workdir, env=env, parse=parse_events, notes=notes,
                        reply_written_by_cli=True)


def nonnegative_seconds(value: str) -> int:
    seconds = int(value)
    if seconds < 0:
        raise argparse.ArgumentTypeError("must be zero or more seconds")
    return seconds


def add_args(p) -> None:
    p.add_argument("--effort", help="reasoning effort, e.g. low / medium / high")
    p.add_argument("--fast", action="store_true", help="use the priority (fast) service tier")
    p.add_argument("--search", action="store_true", help="enable live web search")
    p.add_argument("--keep-session", action="store_true",
                   help="save the session so it can be continued later with --resume")
    p.add_argument("--allow-computer-use", action="store_true",
                   help="use the configured computer-use and browser plugins")
    p.add_argument("--exit-grace", metavar="SECONDS", type=nonnegative_seconds, default=60,
                   help="seconds to wait after detecting the final reply before stopping Codex (default: 60)")


def cli(argv=None) -> int:
    return _runner.main("codex", "Run a brief through Codex non-interactively.", make_plan, add_args, argv)


if __name__ == "__main__":
    sys.exit(cli())
