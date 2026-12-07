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
import io
import os
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO, Callable, Dict, List, Optional, Sequence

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
    reply_written_by_cli: bool = False
    # Gives the saved session a title once the run is over; returns what went wrong, or None.
    name_session: Optional[Callable[[str], Optional[str]]] = None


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
    p.add_argument("--mode", default="full", choices=MODES,
                   help="read: no file edits; write: edits inside the workdir; full (default): unrestricted mode")
    p.add_argument("--workdir", type=Path,
                   help="directory the executor works in (default: current directory)")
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
        base = path.parent / path.stem
    if not text.strip():
        raise InputError("the brief is empty")
    return Task(text=text, base=base)


def stop_process_tree(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                           capture_output=True, text=True, check=True)
        except subprocess.CalledProcessError as e:
            # The process may have exited between polling and taskkill.
            if proc.poll() is None:
                raise RuntimeError(f"taskkill failed for PID {proc.pid}: {e.stderr.strip()}") from e
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                proc.poll()  # Reap the CLI so it does not keep an empty group visible.
                os.killpg(proc.pid, 0)
                time.sleep(0.1)
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            # The entire process group has already exited.
            pass
    proc.wait()


def run_until_reply(executor: str, plan: Plan, task: Task, last: Path,
                    out: BinaryIO, err: BinaryIO, exit_grace: int) -> int:
    started = time.time_ns()
    proc = subprocess.Popen(plan.argv, stdin=subprocess.PIPE, stdout=out, stderr=err,
                            cwd=plan.cwd, env=plan.env, start_new_session=os.name != "nt")
    try:
        with proc.stdin as stdin:
            stdin.write(task.text)
    except BrokenPipeError:
        # As with subprocess.run, report the CLI's own status if it exits before reading stdin.
        pass

    reply_seen_at = None
    while True:
        code = proc.poll()
        if code is not None:
            return code
        now = time.monotonic()
        if reply_seen_at is None:
            try:
                reply = last.stat()
            except FileNotFoundError:
                pass  # The CLI has not written its reply yet.
            else:
                if reply.st_size > 0 and reply.st_mtime_ns >= started:
                    reply_seen_at = now
        timeout = 5
        if reply_seen_at is not None:
            remaining = exit_grace - (now - reply_seen_at)
            if remaining <= 0:
                stop_process_tree(proc)
                print(f"WARN: {executor} wrote its final reply but did not exit within "
                      f"{exit_grace}s; stopped its process tree")
                return 0
            timeout = min(timeout, remaining)
        try:
            return proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            continue


def main(executor: str, description: str, make_plan, add_args=None,
         argv: Optional[Sequence[str]] = None) -> int:
    """make_plan(args, extra, task, workdir, bin_path, last) -> Plan; add_args(parser) adds CLI-specific flags."""
    # The caller is usually another agent reading a pipe. On Windows a pipe gets the legacy code page,
    # which garbles non-ASCII brief paths; print UTF-8 instead.
    if isinstance(sys.stdout, io.TextIOWrapper) and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    own, extra = split_passthrough(sys.argv[1:] if argv is None else argv)
    parser = build_parser(executor, description)
    if add_args is not None:
        add_args(parser)
    args = parser.parse_args(own)
    try:
        task = load_task(args)
        workdir = Path.cwd() if args.workdir is None else args.workdir.resolve()
        if not workdir.is_dir():
            raise InputError(f"--workdir is not a directory: {workdir}")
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
        if plan.reply_written_by_cli:
            code = run_until_reply(executor, plan, task, last, out, errf, args.exit_grace)
        else:
            code = subprocess.run(plan.argv, input=task.text, stdout=out, stderr=errf,
                                  cwd=plan.cwd, env=plan.env, check=False).returncode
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
    if session and plan.name_session is not None:
        problem = plan.name_session(session)
        if problem:
            print(f"WARN: could not name the session: {problem}")
    minutes = (time.monotonic() - started) / 60
    print(f"{executor} exit={code} minutes={minutes:.1f} mode={args.mode} workdir={plan.cwd}")
    if session:
        print(f"session={session}")
    print(f"last={last if last.exists() else '(none)'}")
    print(f"log={log}")
    print(f"err={err}")
    return code
