# Executor: Claude Code

What is specific to Claude Code as an executor (`claude -p`, non-interactive). The general flow is
in [../SKILL.md](../SKILL.md).

## Install and sign in

Install Claude Code and sign in once interactively (`claude`, then follow the login prompt). The
launcher runs the child with **its own** login.

When you dispatch from inside another Claude Code session, the parent exports `ANTHROPIC_*` and
`CLAUDE_CODE_*` variables (credentials, session ids, socket paths). A child that inherits them can
borrow the parent's credentials or be mistaken for the parent session. When the launcher sees it is
running inside a session, it clears both families before starting; keep a specific one with
`--keep-env NAME` if you set it on purpose (for example an API key or a cloud-provider switch you
want the child to use). Started from a plain terminal it clears nothing. `CLAUDE_CONFIG_DIR` and
`CLAUDE_CODE_GIT_BASH_PATH` are always kept. `--dry-run` lists what would be cleared.

## Good at

Judgment-heavy work that benefits from tools and long context: leading a block of work (as a
"leader" in the war-room skill), reviewing a plan or a diff as an independent reviewer, writing that
needs taste, and investigations that need many small decisions along the way.

## Command

```bash
python <skill-dir>/scripts/run_claude.py --task <brief.md> [--mode read|write|full] \
    [--workdir <dir>] [--model <model>] [--effort low|medium|high] [--resume <session>] \
    [--add-dir <dir>] [--keep-env NAME] [--require-closed <program>] [-- <extra claude args>]
```

It runs `claude -p --output-format json ...` with the brief on stdin. The `result` field becomes
`<brief>_last.md`. `--mode` defaults to `full` and `--workdir` defaults to the caller's current
directory.

| Launcher option | Claude Code setting |
|---|---|
| `--mode read` | `--permission-mode dontAsk` and edit tools disallowed: it can read and search; anything that would need approval is refused |
| `--mode write` | `--permission-mode acceptEdits`: file edits are accepted; commands that need approval are refused |
| `--mode full` | `--dangerously-skip-permissions`: everything is allowed. Use only in a workspace you can throw away or review with `git diff` |

## Sessions

The launcher prints `session=<id>`; `--resume <id>` continues it. Resume from the same
`--workdir`, because sessions are stored per project directory.

## Keeping trial runs out of the real environment

Claude Code writes every session under its config directory (`~/.claude/projects/...` by default),
and those show up in the user's history. For tests and trial runs:

1. Create a temporary folder and copy only the credentials file into it (on systems that keep
   credentials in a file, that is `~/.claude/.credentials.json`; on others, sign in once inside the
   temporary config).
2. Set `CLAUDE_CONFIG_DIR` to that folder for the run.
3. Delete the folder, credentials included, when done, and check that nothing new appeared in the
   real `~/.claude/projects`.
