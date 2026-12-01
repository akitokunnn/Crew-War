"""Tests for the executor launchers. No AI CLI or login is needed: a fake CLI stands in for it."""

from __future__ import annotations

import importlib
import io
import json
import os
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "dispatch" / "scripts"
sys.path.insert(0, str(SCRIPTS))

_runner = importlib.import_module("_runner")
run_codex = importlib.import_module("run_codex")
run_gemini = importlib.import_module("run_gemini")
run_claude = importlib.import_module("run_claude")

# A stand-in CLI: echoes stdin into a JSON reply the way each real CLI would, then exits with FAKE_EXIT.
FAKE_CLI = textwrap.dedent(
    """
    import json, os, sys
    kind = os.environ["FAKE_KIND"]
    brief = sys.stdin.buffer.read().decode("utf-8")
    args = sys.argv[1:]
    seen = {"argv": args, "brief": brief,
            "env": sorted(k for k in os.environ if k.startswith(("ANTHROPIC_", "CLAUDE_CODE_", "KEEP_")))}
    with open(os.environ["FAKE_RECORD"], "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False)
    if kind == "codex":
        print(json.dumps({"type": "thread.started", "thread_id": "thread-1"}))
        out = args[args.index("-o") + 1]
        with open(out, "w", encoding="utf-8") as f:
            f.write("reply: " + brief)
    elif kind == "gemini":
        print("Loaded cached credentials.")
        print(json.dumps({"response": "reply: " + brief, "stats": {}}))
    elif kind == "claude":
        print(json.dumps({"type": "result", "is_error": False, "result": "reply: " + brief,
                          "session_id": "sess-9"}))
    elif kind == "garbage":
        print("not json at all")
    sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
    """
)


class LauncherCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.work = self.dir / "work"
        self.work.mkdir()
        self.brief = self.dir / "list-files_brief.md"
        self.brief.write_text("列出这个目录有哪些文件 / list the files\n", encoding="utf-8")
        self.fake = self.dir / "fake_cli.py"
        self.fake.write_text(FAKE_CLI, encoding="utf-8")
        self.record = self.dir / "record.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_launcher(self, module, kind, extra_args=(), env=None, exit_code=0):
        argv = ["--task", str(self.brief), "--mode", "read", "--workdir", str(self.work), *extra_args]
        environ = dict(os.environ, FAKE_KIND=kind, FAKE_RECORD=str(self.record), FAKE_EXIT=str(exit_code))
        environ.update(env or {})
        real_main = _runner.main

        def patched_main(executor, description, make_plan, add_args=None, argv=None):
            def plan_with_fake(args, extra, task, workdir, bin_path, last):
                plan = make_plan(args, extra, task, workdir, bin_path, last)
                plan.argv = [sys.executable, str(self.fake)] + plan.argv[1:]
                return plan
            return real_main(executor, description, plan_with_fake, add_args, argv)

        out = io.StringIO()
        with mock.patch.dict(os.environ, environ, clear=True), \
                mock.patch.object(_runner, "find_bin", return_value="cli"), \
                mock.patch.object(_runner, "main", patched_main), redirect_stdout(out):
            code = module.cli(argv)
        return code, out.getvalue()

    def recorded(self):
        return json.loads(self.record.read_text(encoding="utf-8"))


class TestCommonBehaviour(LauncherCase):
    def test_brief_goes_through_stdin_and_reply_is_saved(self):
        for module, kind in ((run_codex, "codex"), (run_gemini, "gemini"), (run_claude, "claude")):
            with self.subTest(kind=kind):
                code, out = self.run_launcher(module, kind)
                self.assertEqual(code, 0, out)
                seen = self.recorded()
                self.assertIn("列出这个目录", seen["brief"])
                self.assertFalse(any("列出" in a for a in seen["argv"]), "brief text leaked into argv")
                last = self.dir / "list-files_brief_last.md"
                self.assertTrue(last.read_text(encoding="utf-8").startswith("reply: 列出"))
                self.assertTrue((self.dir / f"list-files_brief_{kind}.log").exists())
                self.assertIn(f"{kind} exit=0", out)

    def test_exit_code_is_passed_through(self):
        code, out = self.run_launcher(run_claude, "claude", exit_code=3)
        self.assertEqual(code, 3)
        self.assertIn("claude exit=3", out)

    def test_unreadable_output_with_exit_zero_is_an_error(self):
        code, out = self.run_launcher(run_claude, "garbage")
        self.assertEqual(code, 65)
        self.assertIn("could not be read", out)
        self.assertFalse((self.dir / "list-files_brief_last.md").exists())

    def test_stale_reply_from_an_earlier_run_is_removed(self):
        last = self.dir / "list-files_brief_last.md"
        last.write_text("old", encoding="utf-8")
        code, out = self.run_launcher(run_claude, "garbage", exit_code=1)
        self.assertEqual(code, 1)
        self.assertFalse(last.exists())
        self.assertIn("last=(none)", out)

    def test_passthrough_args_after_double_dash(self):
        code, _ = self.run_launcher(run_gemini, "gemini", ["--", "--debug"])
        self.assertEqual(code, 0)
        self.assertIn("--debug", self.recorded()["argv"])


class TestInputErrors(unittest.TestCase):
    def call(self, argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = run_claude.cli(argv)
        return code, out.getvalue()

    def test_missing_brief(self):
        code, out = self.call(["--task", "does-not-exist.md", "--mode", "read", "--workdir", "."])
        self.assertEqual(code, 64)
        self.assertIn("brief not found", out)

    def test_mode_is_required(self):
        with self.assertRaises(SystemExit), redirect_stdout(io.StringIO()), \
                mock.patch("sys.stderr", io.StringIO()):
            run_claude.cli(["--task", "x.md"])

    def test_empty_brief(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "empty.md"
            p.write_text("  \n", encoding="utf-8")
            code, out = self.call(["--task", str(p), "--mode", "read", "--workdir", d])
        self.assertEqual(code, 64)
        self.assertIn("empty", out)

    def test_workdir_required_outside_git(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.md"
            p.write_text("hello", encoding="utf-8")
            with mock.patch.object(_runner, "git_root", return_value=None):
                code, out = self.call(["--task", str(p), "--mode", "read"])
        self.assertEqual(code, 64)
        self.assertIn("--workdir not given", out)

    def test_missing_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.md"
            p.write_text("hello", encoding="utf-8")
            with mock.patch.object(_runner.shutil, "which", return_value=None):
                code, out = self.call(["--task", str(p), "--mode", "read", "--workdir", d])
        self.assertEqual(code, 127)

    def test_blocked_by_running_program(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.md"
            p.write_text("hello", encoding="utf-8")
            with mock.patch.object(_runner, "running_programs", return_value=["SomeIDE"]):
                code, out = self.call(["--task", str(p), "--mode", "read", "--workdir", d,
                                       "--require-closed", "SomeIDE"])
        self.assertEqual(code, 2)
        self.assertIn("BLOCKED", out)


class TestStdinBrief(unittest.TestCase):
    def test_stdin_brief_uses_name_and_out_dir(self):
        with tempfile.TemporaryDirectory() as d:
            stdin = io.TextIOWrapper(io.BytesIO("说明 brief".encode("utf-8")), encoding="utf-8")
            out = io.StringIO()
            with mock.patch("sys.stdin", stdin), redirect_stdout(out), \
                    mock.patch.object(_runner, "find_bin", return_value="claude"):
                code = run_claude.cli(["--task", "-", "--name", "piped", "--out-dir", d,
                                       "--mode", "read", "--workdir", d, "--dry-run"])
            self.assertEqual(code, 0)
            self.assertIn("argv: claude -p", out.getvalue())


class TestCommandShapes(unittest.TestCase):
    """The flags each launcher passes for each mode, checked with --dry-run."""

    def dry(self, module, *extra):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.md"
            p.write_text("hello", encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out), mock.patch.object(_runner, "find_bin", return_value="cli"):
                code = module.cli(["--task", str(p), "--workdir", d, "--dry-run", *extra])
            self.assertEqual(code, 0)
            return out.getvalue()

    def test_codex_modes_and_tier(self):
        self.assertIn('sandbox_mode=\\"read-only\\"', self.dry(run_codex, "--mode", "read"))
        self.assertIn('sandbox_mode=\\"danger-full-access\\"', self.dry(run_codex, "--mode", "full"))
        self.assertIn('service_tier=\\"default\\"', self.dry(run_codex, "--mode", "read"))
        self.assertIn('service_tier=\\"priority\\"', self.dry(run_codex, "--mode", "read", "--fast"))
        resumed = self.dry(run_codex, "--mode", "read", "--resume", "abc")
        self.assertIn("exec resume abc", resumed)
        self.assertNotIn("--cd", resumed)
        self.assertIn("model_reasoning_effort=high", self.dry(run_codex, "--mode", "read", "--effort", "high"))

    def test_gemini_modes_and_session(self):
        self.assertIn("--approval-mode plan", self.dry(run_gemini, "--mode", "read"))
        self.assertIn("--approval-mode yolo", self.dry(run_gemini, "--mode", "full"))
        self.assertIn("--session-id", self.dry(run_gemini, "--mode", "read"))
        self.assertIn("--resume s1", self.dry(run_gemini, "--mode", "read", "--resume", "s1"))

    def test_claude_modes(self):
        self.assertIn("--permission-mode dontAsk", self.dry(run_claude, "--mode", "read"))
        self.assertIn("--permission-mode acceptEdits", self.dry(run_claude, "--mode", "write"))
        self.assertIn("--dangerously-skip-permissions", self.dry(run_claude, "--mode", "full"))


class TestEnvironment(unittest.TestCase):
    def test_claude_clears_parent_session_variables_inside_a_session(self):
        env = {"ANTHROPIC_API_KEY": "x", "ANTHROPIC_BASE_URL": "y", "CLAUDE_CODE_SESSION_ID": "z",
               "CLAUDECODE": "1", "CLAUDE_CONFIG_DIR": "/tmp/cfg", "CLAUDE_CODE_GIT_BASH_PATH": "b", "PATH": "p"}
        out, cleared = run_claude.child_env(env, [])
        self.assertEqual(out, {"CLAUDE_CONFIG_DIR": "/tmp/cfg", "CLAUDE_CODE_GIT_BASH_PATH": "b", "PATH": "p"})
        self.assertIn("ANTHROPIC_API_KEY", cleared)

    def test_claude_keeps_everything_from_a_plain_terminal(self):
        env = {"ANTHROPIC_API_KEY": "x", "CLAUDE_CODE_USE_BEDROCK": "1", "PATH": "p"}
        out, cleared = run_claude.child_env(env, [])
        self.assertEqual(out, env)
        self.assertEqual(cleared, [])

    def test_keep_env_overrides_the_clearing(self):
        env = {"ANTHROPIC_API_KEY": "x", "CLAUDE_CODE_SESSION_ID": "z"}
        out, _ = run_claude.child_env(env, ["ANTHROPIC_API_KEY"])
        self.assertEqual(out, {"ANTHROPIC_API_KEY": "x"})

    def test_other_executors_drop_only_parent_session_identity(self):
        env = {"ANTHROPIC_API_KEY": "x", "CLAUDE_CODE_SESSION_ID": "z", "CODEX_THREAD_ID": "t",
               "CODEX_HOME": "/h"}
        out = _runner.scrub_env(env, _runner.PARENT_SESSION_PREFIXES, _runner.PARENT_SESSION_NAMES, [])
        self.assertEqual(out, {"ANTHROPIC_API_KEY": "x", "CODEX_HOME": "/h"})


class TestParsers(unittest.TestCase):
    def test_codex_thread_id(self):
        raw = "\n".join([json.dumps({"type": "thread.started", "thread_id": "t-1"}),
                         json.dumps({"type": "turn.started"})])
        self.assertEqual(run_codex.parse_events(raw).session, "t-1")

    def test_gemini_error_object_is_an_error(self):
        parse = run_gemini.make_parse("s")
        with self.assertRaises(ValueError):
            parse(json.dumps({"error": {"message": "quota"}}))

    def test_claude_is_error_is_an_error(self):
        with self.assertRaises(ValueError):
            run_claude.parse(json.dumps({"is_error": True, "result": "boom"}))


if __name__ == "__main__":
    unittest.main()
