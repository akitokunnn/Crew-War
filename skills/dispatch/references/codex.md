# Executor: Codex

What is specific to Codex. The general flow is in [../SKILL.md](../SKILL.md).

## Install and sign in

Install the Codex CLI and sign in once with `codex login` (or configure it as its own docs
describe). The launcher uses whatever account and `~/.codex/config.toml` the CLI already has.
Desktop apps sometimes bundle their own copy of the CLI; the launcher uses the one on `PATH`, which
may be older. If the log mentions unknown model metadata, update the CLI (not while a run is going,
since some systems lock the executable).

## Good at

Following a precise brief for a long time: wide read-only surveys with `file:line` evidence,
mechanical edits across many files, running long build and test cycles, writing delivery notes.
It tends to have generous usage limits, which makes it the natural home for quota-hungry work.

## Command

```bash
python <skill-dir>/scripts/run_codex.py --task <brief.md> [--mode read|write|full] \
    [--workdir <dir>] [--model <model>] [--effort low|medium|high] [--resume <session>] \
    [--add-dir <dir>] [--search] [--fast] [--allow-computer-use] [--exit-grace SECONDS] \
    [--require-closed <program>] [-- <extra codex args>]
```

It runs `codex exec --json -o <brief>_last.md ... -` with the brief on stdin. `--mode` defaults to
`full` and `--workdir` defaults to the caller's current directory. The launcher always passes
`--skip-git-repo-check`, so it also works outside Git repositories.

| Launcher option | Codex setting |
|---|---|
| `--mode read / write / full` | `sandbox_mode` = `read-only` / `workspace-write` / `danger-full-access` |
| `--effort` | `model_reasoning_effort` |
| `--search` | live web search; ask for a source link and date with every finding |
| `--fast` | the priority service tier. Without it the launcher pins the normal tier, so a config default cannot make every background run the expensive one |
| `--allow-computer-use` | use existing plugin and MCP settings. By default the launcher disables the computer-use and browser plugins, and the `node_repl` MCP server when the config defines it |

After detecting a fresh, nonempty final reply, the launcher waits up to `--exit-grace SECONDS`
(default `60`) for Codex to exit. If it is still running, the launcher stops this run's process tree,
prints a warning, and returns exit code `0`. A normal exit retains Codex's own exit code.

## Sandbox notes

- `read` cannot write files. Tell the executor to put its whole answer in its final reply; you read
  it from `_last.md`.
- On some systems (notably Windows, depending on how Codex's sandbox is set up) the `read-only` and
  `workspace-write` sandboxes block shell commands entirely, or run them as a different account so
  Git reports "dubious ownership" and browsers fail to start. If a read task comes back saying its
  commands were blocked, run it with `--mode full` and state "read-only" in the brief, preferably on a
  snapshot or a throwaway worktree; your review of `git status` is the guard.
- Writing outside the work directory under `write` needs `--add-dir`.

## Sessions

By default the launcher runs Codex with `--ephemeral`: nothing is saved, so background runs do not
pile up in Codex desktop apps. Pass `--keep-session` when you may want to correct the run in place;
the launcher then prints `session=<id>` (the Codex thread id), and `--resume <id>` continues that
thread with a new brief, which is how small corrections should go (see `../SKILL.md` section 9). Directories and
sandbox are inherited from the original run when resuming.

`codex exec` leaves a saved session untitled, so after a `--keep-session` run the launcher titles it
through Codex's app server (`thread/name/set`): the brief's first heading, after the war's name when
the brief starts with a war line, cut to 50 characters. A resumed session keeps its first title. If
naming fails the run still counts; the launcher prints a `WARN:` line.

## Keeping trial runs out of the real environment

Codex records sessions under `CODEX_HOME` (default `~/.codex`), and desktop apps may list them. For
test or trial runs, point `CODEX_HOME` at a temporary folder that contains only a copy of
`auth.json`, and delete the folder afterwards.
