"""Tests for the executor launchers. No AI CLI or login is needed: a fake CLI stands in for it."""

from __future__ import annotations

import csv
import importlib
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import textwrap
import time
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
detect = importlib.import_module("detect")

# A stand-in CLI: echoes stdin into a JSON reply the way each real CLI would, then exits with FAKE_EXIT.
FAKE_CLI = textwrap.dedent(
    """
    import json, os, signal, subprocess, sys, time
    kind = os.environ["FAKE_KIND"]
    brief = sys.stdin.buffer.read().decode("utf-8")
    args = sys.argv[1:]
    seen = {"argv": args, "brief": brief, "cwd": os.getcwd(), "pid": os.getpid(),
            "env": sorted(k for k in os.environ if k.startswith(("ANTHROPIC_", "CLAUDE_CODE_", "KEEP_")))}
    hangs = kind == "codex" and os.environ.get("FAKE_HANG") == "1"
    if hangs:
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                                 stdin=subprocess.DEVNULL)
        seen["child_pid"] = child.pid
        if os.name != "nt":
            def reap_child_then_exit(signum, frame):
                child.wait()
                sys.exit(0)
            signal.signal(signal.SIGTERM, reap_child_then_exit)
    with open(os.environ["FAKE_RECORD"], "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False)
    if kind == "codex":
        print(json.dumps({"type": "thread.started", "thread_id": "thread-1"}), flush=True)
        out = args[args.index("-o") + 1]
        with open(out, "w", encoding="utf-8") as f:
            f.write("reply: " + brief)
        if hangs:
            time.sleep(30)
            child.wait()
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

    def run_launcher(self, module, kind, extra_args=(), env=None, exit_code=0, launcher_args=None):
        if launcher_args is None:
            launcher_args = ["--mode", "read", "--workdir", str(self.work)]
        argv = ["--task", str(self.brief), *launcher_args, *extra_args]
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

    def test_workdir_defaults_to_invoking_directory(self):
        original_cwd = Path.cwd()
        try:
            os.chdir(self.work)
            code, out = self.run_launcher(run_gemini, "gemini", launcher_args=["--mode", "read"])
        finally:
            os.chdir(original_cwd)
        self.assertEqual(code, 0, out)
        self.assertEqual(Path(self.recorded()["cwd"]).resolve(), self.work.resolve())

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


class TestCodexExit(LauncherCase):
    def test_stops_hanging_codex_after_final_reply(self):
        start = time.monotonic()
        code, out = self.run_launcher(run_codex, "codex", ["--exit-grace", "1"], env={"FAKE_HANG": "1"})
        self.assertLess(time.monotonic() - start, 15)
        self.assertEqual(code, 0, out)
        self.assertIn("WARN: codex wrote its final reply but did not exit within 1s; stopped its process tree", out)
        self.assertIn("session=thread-1", out)
        self.assertTrue((self.dir / "list-files_brief_last.md").read_text(encoding="utf-8").startswith("reply: "))
        seen = self.recorded()
        for pid in (seen["pid"], seen["child_pid"]):
            with self.subTest(pid=pid):
                if os.name == "nt":
                    processes = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                                               capture_output=True, text=True, check=True)
                    self.assertFalse(any(len(row) > 1 and row[1] == str(pid)
                                         for row in csv.reader(processes.stdout.splitlines())), processes.stdout)
                else:
                    with self.assertRaises(ProcessLookupError):
                        os.kill(pid, 0)

    def test_normal_codex_exit_keeps_status_without_warning(self):
        for expected in (0, 3):
            with self.subTest(exit_code=expected):
                code, out = self.run_launcher(run_codex, "codex", ["--exit-grace", "1"], exit_code=expected)
                self.assertEqual(code, expected, out)
                self.assertNotIn("WARN:", out)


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

    def test_empty_brief(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "empty.md"
            p.write_text("  \n", encoding="utf-8")
            code, out = self.call(["--task", str(p), "--mode", "read", "--workdir", d])
        self.assertEqual(code, 64)
        self.assertIn("empty", out)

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


class TestPipedOutput(unittest.TestCase):
    def test_non_ascii_brief_path_survives_a_pipe(self):
        # The dispatching agent reads the launcher through a pipe; on Windows that used to get the legacy
        # code page and garble the paths it needs.
        with tempfile.TemporaryDirectory() as d:
            brief = Path(d) / "冒烟_任务书.md"
            brief.write_text("hello", encoding="utf-8")
            fake_bin = Path(d) / "codex-bin"
            fake_bin.write_text("", encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
            r = subprocess.run([sys.executable, str(SCRIPTS / "run_codex.py"), "--task", str(brief),
                                "--workdir", d, "--bin", str(fake_bin), "--dry-run"],
                               capture_output=True, env=env, check=False)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("冒烟_任务书_last.md", r.stdout.decode("utf-8"))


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

    def test_codex_sessions_are_ephemeral_unless_kept(self):
        self.assertIn("--ephemeral", self.dry(run_codex))
        self.assertNotIn("--ephemeral", self.dry(run_codex, "--keep-session"))
        self.assertNotIn("--ephemeral", self.dry(run_codex, "--resume", "abc"))

    def test_mode_defaults_to_full(self):
        for module, full_flag in ((run_codex, 'sandbox_mode=\\"danger-full-access\\"'),
                                  (run_gemini, "--approval-mode yolo"),
                                  (run_claude, "--dangerously-skip-permissions")):
            with self.subTest(module=module.__name__):
                self.assertIn(full_flag, self.dry(module))

    def codex_home(self, config):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        if config is not None:
            (Path(home.name) / "config.toml").write_text(config, encoding="utf-8")
        return mock.patch.dict(os.environ, {"CODEX_HOME": home.name})

    def test_codex_disables_computer_use_unless_allowed(self):
        with self.codex_home("[mcp_servers.node_repl]\ncommand = 'node_repl.exe'\n"):
            default = self.dry(run_codex)
            allowed = self.dry(run_codex, "--allow-computer-use")
        plugins = ("computer-use@openai-bundled", "unified-computer-use@openai-bundled",
                   "browser@openai-bundled", "chrome@openai-bundled")
        settings = [f"plugins.{plugin}.enabled=false" for plugin in plugins]
        settings.append("mcp_servers.node_repl.enabled=false")
        for setting in settings:
            with self.subTest(setting=setting):
                self.assertIn(f"-c {setting}", default)
                self.assertNotIn(setting, allowed)
        self.assertIn("--skip-git-repo-check", default)

    def test_codex_leaves_an_undefined_node_repl_alone(self):
        # Overriding an MCP server the config does not define makes Codex refuse to start.
        for config in (None, "model = 'x'\n"):
            with self.subTest(config=config), self.codex_home(config):
                self.assertNotIn("node_repl", self.dry(run_codex))

    def test_codex_titles_only_a_new_saved_session(self):
        self.assertIn("the saved session is titled: b", self.dry(run_codex, "--keep-session"))
        self.assertNotIn("titled", self.dry(run_codex))
        self.assertNotIn("titled", self.dry(run_codex, "--keep-session", "--resume", "abc"))

    def test_codex_session_title(self):
        self.assertEqual(run_codex.session_title("intro\n# Parser: split the tokenizer\n## Steps\n", "f"),
                         "Parser: split the tokenizer")
        self.assertEqual(run_codex.session_title("War: 20261207-0930-checkout-retry 结账重试\n\n# 重试逻辑\n", "f"),
                         "结账重试 · 重试逻辑")
        self.assertEqual(run_codex.session_title("no heading here", "list-files_brief"), "list-files_brief")
        long = run_codex.session_title("# " + "x" * 80, "f")
        self.assertEqual(len(long), run_codex.TITLE_LIMIT)
        self.assertTrue(long.endswith("…"))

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


class TestCodexSessionName(LauncherCase):
    # Run as `python app-server`: answers like Codex's app server and records the naming request.
    FAKE_APP_SERVER = textwrap.dedent(
        """
        import json, os, sys
        for line in sys.stdin.buffer:
            req = json.loads(line)
            if req.get("method") == "thread/name/set":
                with open("named.json", "w", encoding="utf-8") as f:
                    json.dump(req["params"], f, ensure_ascii=False)
                reply = {"error": {"message": "no rollout"}} if os.environ.get("FAKE_FAIL") else {"result": {}}
            elif "id" in req:
                reply = {"result": {}}
            else:
                continue
            print(json.dumps({"id": req["id"], **reply}), flush=True)
        """
    )

    def test_name_thread_talks_to_the_app_server(self):
        (self.work / "app-server").write_text(self.FAKE_APP_SERVER, encoding="utf-8")
        env = dict(os.environ)
        self.assertIsNone(run_codex.name_thread(sys.executable, env, self.work, "t-1", "结账重试 · 重试逻辑"))
        named = json.loads((self.work / "named.json").read_text(encoding="utf-8"))
        self.assertEqual(named, {"threadId": "t-1", "name": "结账重试 · 重试逻辑"})
        env["FAKE_FAIL"] = "1"
        self.assertEqual(run_codex.name_thread(sys.executable, env, self.work, "t-1", "x"), "no rollout")

    def test_kept_session_is_named_after_the_run(self):
        self.brief.write_text("# 列出文件\n\n列出这个目录有哪些文件\n", encoding="utf-8")
        with mock.patch.object(run_codex, "name_thread", return_value="boom") as name:
            code, out = self.run_launcher(run_codex, "codex", ["--keep-session"])
        self.assertEqual(code, 0, out)
        self.assertEqual(name.call_args.args[3:], ("thread-1", "列出文件"))
        self.assertIn("WARN: could not name the session: boom", out)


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


def write_fake_command(directory: Path, script: str) -> Path:
    fake = directory / "fake_cli.py"
    fake.write_text(textwrap.dedent(script), encoding="utf-8")
    if os.name == "nt":
        command = directory / "codex.cmd"
        command.write_text(f'@echo off\n"{sys.executable}" "{fake}" %*\n', encoding="utf-8")
    else:
        command = directory / "codex"
        command.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(fake))} \"$@\"\n",
                           encoding="utf-8")
        command.chmod(0o755)
    return command


class TestDetect(unittest.TestCase):
    def test_reports_cli_on_path_in_text_and_json(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            bin_dir = directory / "bin"
            bin_dir.mkdir()
            command = write_fake_command(bin_dir, """\
                import sys
                if sys.argv[1:] == ["--version"]:
                    print("codex 1.2.3")
                    print("fake build")
                elif sys.argv[1:] == ["login", "status"]:
                    print("not logged in", file=sys.stderr)
                    print("extra details", file=sys.stderr)
                    sys.exit(7)
                else:
                    sys.exit(99)
                """)
            invocation = [sys.executable, str(SCRIPTS / "detect.py")]
            env = dict(os.environ, PATH=str(bin_dir))
            plain = subprocess.run(invocation, env=env, cwd=d, capture_output=True, text=True, check=True).stdout
            encoded = subprocess.run([*invocation, "--json"], env=env, cwd=d, capture_output=True,
                                     text=True, check=True).stdout

        self.assertIn("codex 1.2.3", plain)
        self.assertIn("gemini: not on PATH", plain)
        self.assertIn("claude: not on PATH", plain)
        self.assertEqual(plain.count("login: not checked"), 2)
        self.assertIn("login: exit=7", plain)
        self.assertIn("not logged in", plain)
        self.assertNotIn("extra details", plain)
        report = json.loads(encoded)
        self.assertEqual(Path(report["codex"]["path"]), command)
        self.assertEqual(report["codex"]["version"]["output"], "codex 1.2.3\nfake build")
        self.assertEqual(report["codex"]["login"], {"status": "completed", "exit_code": 7, "output": "not logged in"})
        for executor in ("gemini", "claude"):
            self.assertIsNone(report[executor]["path"])
            self.assertEqual(report[executor]["login"]["status"], "not checked")

    def test_version_probe_times_out_with_wrapped_cli(self):
        with tempfile.TemporaryDirectory() as d:
            command = write_fake_command(Path(d), """\
                import time
                time.sleep(10)
                """)
            start = time.monotonic()
            with mock.patch.object(detect, "PROBE_TIMEOUT", 1):
                result = detect.probe([str(command), "--version"])
        self.assertLess(time.monotonic() - start, 8)
        self.assertEqual(result["status"], "timeout")


if __name__ == "__main__":
    unittest.main()
