"""Shared plumbing for the executor launchers (run_codex.py, run_gemini.py, run_claude.py).

Each launcher builds one non-interactive CLI command; this module handles everything else:

* the brief is read from a file (or from stdin with ``--task -``) and fed to the CLI on stdin,
  so non-ASCII text never travels through command-line arguments;
* logs land next to the brief: ``<brief>_<executor>.log`` (stdout) and ``<brief>_<executor>.err.log``;
* the executor's final reply is saved as ``<brief>_last.md``;
* the last line printed is ``<executor> exit=<code> ...`` so a background caller sees the outcome.

Exit codes: the CLI's own code, or 2 (a --require-closed program is running), 64 (bad input),
65 (the CLI exited 0 but its output could not be read), 127 (CLI not found).

Standard library only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

MODES = ("read", "write", "full")

# A child executor is its own session. It must not inherit the parent session's identity
# (otherwise it can be mistaken for, or write into, the parent's session).
PARENT_SESSION_PREFIXES = ("CLAUDE_CODE_",)
PARENT_SESSION_NAMES = ("CLAUDECODE", "CODEX_THREAD_ID")


class InputError(Exception):
    """Bad arguments or a missing file; maps to exit code 64."""


@dataclass
class Plan:
    """What a launcher wants to run."""

    argv: List[str]
    cwd: Path
    env: Dict[str, str]
    # Reads the CLI's stdout: the final reply (when the CLI does not write it itself) and the session id.
    parse: Optional[Callable[[str], "Parsed"]] = None
    notes: List[str] = field(default_factory=list)


@dataclass
class Parsed:
    reply: Optional[str]  # None: the CLI already wrote the last reply itself
    session: Optional[str] = None


def build_parser(executor: str, description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog=f"run_{executor}.py",
        description=description,
        epilog="Arguments after a bare `--` are passed to the CLI unchanged.",
    )
    p.add_argument("--task", required=True, help="brief file (UTF-8), or - to read it from stdin")
    p.add_argument("--mode", required=True, choices=MODES,
                   help="read: no file edits; write: edits inside the workdir; full: no sandbox, auto-approve everything")
    p.add_argument("--workdir", help="directory the executor works in (default: git root of the brief's folder)")
    p.add_argument("--name", help="base name for outputs when --task is - (default: task-<timestamp>)")
    p.add_argument("--out-dir", help="where outputs go when --task is - (default: current directory)")
    p.add_argument("--model", help="model to use (default: the CLI's own default)")
    p.add_argument("--resume", metavar="SESSION", help="continue an earlier session of this executor")
    p.add_argument("--add-dir", action="append", default=[], help="extra directory the executor may use (repeatable)")
    p.add_argument("--require-closed", action="append", default=[], metavar="PROCESS",
                   help="refuse to start (exit 2) while this program is running (repeatable)")
    p.add_argument("--keep-env", action="append", default=[], metavar="NAME",
                   help="keep this environment variable even though it would normally be cleared (repeatable)")
    p.add_argument("--bin", help="path to the CLI executable (default: looked up on PATH)")
    p.add_argument("--dry-run", action="store_true", help="print the command and exit without running it")
    return p


def split_passthrough(argv: Sequence[str]):
    argv = list(argv)
    if "--" in argv:
        i = argv.index("--")
        return argv[:i], argv[i + 1:]
    return argv, []


def scrub_env(env: Dict[str, str], prefixes: Sequence[str], names: Sequence[str], keep: Sequence[str]) -> Dict[str, str]:
    out = {}
    for k, v in env.items():
        drop = k in names or any(k.startswith(p) for p in prefixes)
        if drop and k not in keep:
            continue
        out[k] = v
    return out


def git_root(path: Path) -> Optional[Path]:
    try:
        r = subprocess.run(["git", "-C", str(path), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return Path(r.stdout.strip())


def running_programs(names: Sequence[str]) -> List[str]:
    found = []
    for name in names:
        if os.name == "nt":
            exe = name if name.lower().endswith(".exe") else name + ".exe"
            r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe}", "/NH", "/FO", "CSV"],
                               capture_output=True, text=True, check=False)
            if f'"{exe.lower()}"' in r.stdout.lower():
                found.append(name)
        else:
            r = subprocess.run(["pgrep", "-x", name], capture_output=True, text=True, check=False)
            if r.returncode == 0:
                found.append(name)
    return found


def find_bin(name: str, override: Optional[str]) -> str:
    if override:
        if not Path(override).exists():
            raise FileNotFoundError(override)
        return override
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(name)
    return found


@dataclass
class Task:
    text: bytes
    base: Path  # outputs are <base>_last.md etc.
    folder: Path


def load_task(args) -> Task:
    if args.task == "-":
        text = sys.stdin.buffer.read()
        folder = Path(args.out_dir or ".").resolve()
        if not folder.is_dir():
            raise InputError(f"--out-dir is not a directory: {folder}")
        name = args.name or "task-" + _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        base = folder / name
    else:
        path = Path(args.task)
        if not path.is_file():
            raise InputError(f"brief not found: {path}")
        path = path.resolve()
        text = path.read_bytes()
        folder = path.parent
        base = folder / path.stem
    if not text.strip():
        raise InputError("the brief is empty")
    return Task(text=text, base=base, folder=folder)


def resolve_workdir(args, task: Task) -> Path:
    if args.workdir:
        wd = Path(args.workdir).resolve()
        if not wd.is_dir():
            raise InputError(f"--workdir is not a directory: {wd}")
        return wd
    root = git_root(task.folder)
    if root is None:
        raise InputError(f"--workdir not given and the brief's folder is not inside a git repo: {task.folder}")
    return root


def main(executor: str, description: str, make_plan, add_args=None,
         argv: Optional[Sequence[str]] = None) -> int:
    """make_plan(args, extra, task, workdir, bin_path, last) -> Plan; add_args(parser) adds CLI-specific flags."""
    own, extra = split_passthrough(sys.argv[1:] if argv is None else argv)
    parser = build_parser(executor, description)
    if add_args is not None:
        add_args(parser)
    args = parser.parse_args(own)
    try:
        task = load_task(args)
        workdir = resolve_workdir(args, task)
        for d in args.add_dir:
            if not Path(d).is_dir():
                raise InputError(f"--add-dir is not a directory: {d}")
    except InputError as e:
        print(f"ERROR: {e}")
        return 64

    busy = running_programs(args.require_closed)
    if busy:
        print("BLOCKED: close these programs first: " + ", ".join(busy))
        return 2

    try:
        bin_path = find_bin(executor, args.bin)
    except FileNotFoundError as e:
        print(f"ERROR: {executor} CLI not found: {e}")
        return 127

    last = Path(f"{task.base}_last.md")
    log = Path(f"{task.base}_{executor}.log")
    err = Path(f"{task.base}_{executor}.err.log")
    plan = make_plan(args, extra, task, workdir, bin_path, last)

    if args.dry_run:
        print("cwd: " + str(plan.cwd))
        print("argv: " + subprocess.list2cmdline(plan.argv))
        for n in plan.notes:
            print("note: " + n)
        return 0

    if last.exists():
        last.unlink()  # never report a reply left over from an earlier run
    started = time.monotonic()
    with open(log, "wb") as out, open(err, "wb") as errf:
        proc = subprocess.run(plan.argv, input=task.text, stdout=out, stderr=errf,
                              cwd=str(plan.cwd), env=plan.env, check=False)
    code = proc.returncode
    session = None
    if plan.parse is not None:
        raw = log.read_text(encoding="utf-8", errors="replace")
        try:
            parsed = plan.parse(raw)
        except (ValueError, KeyError, TypeError) as e:
            parsed = None
            if code == 0:
                print(f"ERROR: {executor} exited 0 but its output could not be read "
                      f"({type(e).__name__}: {e}); see {log}")
                code = 65
            else:
                print(f"ERROR: {executor} failed with no readable reply; see {err}")
        if parsed is not None:
            if parsed.reply is not None:
                last.write_text(parsed.reply, encoding="utf-8")
            session = parsed.session
    minutes = (time.monotonic() - started) / 60
    print(f"{executor} exit={code} minutes={minutes:.1f} mode={args.mode} workdir={plan.cwd}")
    if session:
        print(f"session={session}")
    print(f"last={last if last.exists() else '(none)'}")
    print(f"log={log}")
    print(f"err={err}")
    return code
