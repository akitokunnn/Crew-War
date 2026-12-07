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
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _runner  # noqa: E402

SANDBOX = {"read": "read-only", "write": "workspace-write", "full": "danger-full-access"}
DESKTOP_PLUGINS = (
    "computer-use@openai-bundled",
    "unified-computer-use@openai-bundled",
    "browser@openai-bundled",
    "chrome@openai-bundled",
)
TITLE_LIMIT = 50


def has_node_repl(env: Dict[str, str]) -> bool:
    """Whether Codex's config defines the node_repl MCP server; overriding an undefined one is an error."""
    config = Path(env.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    try:
        text = config.read_text(encoding="utf-8")
    except OSError:
        return False
    return re.search(r'^\s*\[\s*mcp_servers\."?node_repl\b', text, re.M) is not None


def session_title(brief: str, fallback: str) -> str:
    """The brief's first heading (or its file name), after the war's name when the brief has a war line."""
    heading = re.search(r"^#+\s+(.+?)\s*$", brief, re.M)
    war = re.search(r"^War: \S+ +(.+?)\s*$", brief, re.M)
    title = heading.group(1) if heading else fallback
    if war:
        title = f"{war.group(1)} · {title}"
    return title if len(title) <= TITLE_LIMIT else title[:TITLE_LIMIT - 1] + "…"


def name_thread(bin_path: str, env: Dict[str, str], cwd: Path, thread: str, name: str) -> Optional[str]:
    """Set a saved thread's title through the app server (`thread/name/set`); returns an error or None."""
    requests = [
        {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "run_codex", "version": "1"}}},
        {"method": "initialized"},
        {"id": 2, "method": "thread/name/set", "params": {"threadId": thread, "name": name}},
    ]
    try:
        proc = subprocess.Popen([bin_path, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, cwd=cwd, env=env)
    except OSError as e:
        return str(e)
    # The app server quits at the end of its input without answering, so stdin stays open until the reply.
    timer = threading.Timer(30, _runner.stop_process_tree, [proc])
    timer.start()
    try:
        proc.stdin.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in requests).encode("utf-8"))
        proc.stdin.flush()
        for line in proc.stdout:
            reply = json.loads(line)
            if reply.get("id") == 2:
                return reply["error"].get("message", "error") if "error" in reply else None
        return "the app server exited without answering"
    except (OSError, ValueError) as e:
        return str(e)
    finally:
        timer.cancel()
        proc.stdin.close()
        proc.wait()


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
    env = _runner.scrub_env(dict(os.environ), _runner.PARENT_SESSION_PREFIXES,
                            _runner.PARENT_SESSION_NAMES, args.keep_env)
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
        if has_node_repl(env):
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
    notes = []
    if args.resume and args.add_dir:
        notes.append("--add-dir is ignored when resuming; the session keeps its original directories")
    name_session = None
    # `codex exec` leaves a saved session untitled; a resumed one keeps the title of its first run.
    if args.keep_session and not args.resume:
        title = session_title(task.text.decode("utf-8-sig", errors="replace"), task.base.name)
        notes.append(f"the saved session is titled: {title}")
        name_session = lambda thread: name_thread(bin_path, env, workdir, thread, title)  # noqa: E731
    return _runner.Plan(argv=argv, cwd=workdir, env=env, parse=parse_events, notes=notes,
                        reply_written_by_cli=True, name_session=name_session)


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
