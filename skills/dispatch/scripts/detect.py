#!/usr/bin/env python3
"""Report the executor CLIs on PATH and check the existing Codex login."""

from __future__ import annotations

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # The probe must not create import caches.

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from _runner import stop_process_tree


PROBE_TIMEOUT = 20
EXECUTORS = ("codex", "gemini", "claude")


def find_on_path(name: str):
    path = os.environ.get("PATH", "")
    if os.name != "nt":
        return shutil.which(name, path=path)
    # Windows shutil.which can search the current directory even when it is outside PATH.
    suffixes = os.environ.get("PATHEXT", "").split(os.pathsep)
    for directory in filter(None, path.split(os.pathsep)):
        for suffix in suffixes:
            candidate = Path(directory).absolute() / (name + suffix)
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    return None


def probe(argv):
    with subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", start_new_session=os.name != "nt") as proc:
        try:
            output, _ = proc.communicate(timeout=PROBE_TIMEOUT)
        except subprocess.TimeoutExpired:
            # A CLI wrapper's child can keep the output pipe open after the wrapper is stopped.
            stop_process_tree(proc)
            output, _ = proc.communicate()
            return {"status": "timeout", "exit_code": None, "output": output.rstrip()}
        return {"status": "completed", "exit_code": proc.returncode, "output": output.rstrip()}


def detect(name: str) -> dict:
    found = find_on_path(name)
    path = str(Path(found).absolute()) if found is not None else None
    version = probe([path, "--version"]) if path else {"status": "not found"}
    if name != "codex":
        login = {"status": "not checked"}
    elif path is None:
        login = {"status": "not found"}
    else:
        login = probe([path, "login", "status"])
        login["output"] = login["output"].partition("\n")[0]
    return {"path": path, "version": version, "login": login}


def print_probe(label: str, result: dict) -> None:
    status = result["status"]
    if status == "completed":
        status = f"exit={result['exit_code']}"
    elif status == "timeout":
        status = f"timed out after {PROBE_TIMEOUT}s"
    print(f"  {label}: {status}")
    if result.get("output"):
        for line in result["output"].splitlines():
            print(f"    {line}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args()
    report = {name: detect(name) for name in EXECUTORS}
    if args.json:
        print(json.dumps(report))
    else:
        for name, result in report.items():
            print(f"{name}: {result['path'] or 'not on PATH'}")
            print_probe("version", result["version"])
            print_probe("login", result["login"])


if __name__ == "__main__":
    main()
